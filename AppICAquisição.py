import sys
import csv
import numpy as np
import pyqtgraph as pg
import sounddevice as sd
from scipy.signal import welch, csd, lfilter, windows
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QTabWidget, QHBoxLayout, QVBoxLayout,
                             QFormLayout, QGroupBox, QLabel, QPushButton, QComboBox, QCheckBox, QLineEdit,
                             QSpinBox, QDoubleSpinBox, QListWidget, QAbstractItemView, QScrollArea,
                             QFileDialog, QMessageBox)
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT

try:
    import nidaqmx
    from nidaqmx.constants import AcquisitionType
    HAS_DAQ = True
except ImportError:
    HAS_DAQ = False

pg.setConfigOptions(background='w', foreground='k', antialias=False)


def dsb(v, lo=0.0, hi=1e6, dec=3, step=None, suf=""):
    s = QDoubleSpinBox()
    s.setRange(lo, hi)
    s.setDecimals(dec)
    s.setValue(v)
    if step:
        s.setSingleStep(step)
    if suf:
        s.setSuffix(suf)
    return s


def row(form, txt, w):
    form.addRow(txt, w)
    return w


def btn(txt, fn):
    b = QPushButton(txt)
    b.clicked.connect(lambda _=False: fn())
    return b


class AcousticProcessor:
    P0 = 20e-6
    I0 = 1e-12
    OCT_IS = [125, 250, 500, 1000, 2000, 4000]
    THIRD = [125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000]
    OCT_INT = [63, 125, 250, 500, 1000, 2000, 4000, 8000]

    @staticmethod
    def _db(x, ref):
        return 10 * np.log10(np.abs(x) / ref + 1e-12)

    @staticmethod
    def _band(f, y, centers, frac, op='mean'):
        r = 2 ** (1 / (2 * frac))
        out = []
        for fc in centers:
            m = (f >= fc / r) & (f < fc * r)
            if not m.any():
                out.append(np.nan if op == 'mean' else 0.0)
            else:
                out.append(y[m].mean() if op == 'mean' else y[m].sum())
        return np.array(out)

    @staticmethod
    def _avg(lst, fs, n):
        g11 = g22 = g12 = 0
        for x in lst:
            f, a = welch(x[0], fs, 'hann', n, n // 2)
            _, b = welch(x[1], fs, 'hann', n, n // 2)
            _, c = csd(x[0], x[1], fs, 'hann', n, n // 2)
            g11, g22, g12 = g11 + a, g22 + b, g12 + c
        k = len(lst)
        return f, g11 / k, g22 / k, g12 / k

    def calibrate_channel(self, sig, fs, ref_db=114.0, f_cal=1000.0):
        x = np.asarray(sig, float)
        x = x - x.mean()
        n = len(x)
        w = windows.flattop(n)
        X = np.abs(np.fft.rfft(x * w)) * 2 / (w.sum() + 1e-12)

        def amp(fr):
            k = int(round(fr * n / fs))
            if k + 4 >= len(X):
                return 0.0
            return X[max(k - 3, 0):k + 4].max()

        a1 = amp(f_cal)
        p_ref = self.P0 * 10 ** (ref_db / 20)
        sens = (a1 / np.sqrt(2)) * 1000 / p_ref
        harm = np.sqrt(sum(amp(h * f_cal) ** 2 for h in range(2, 6)))
        return sens, 100 * harm / (a1 + 1e-12)

    def process_in_situ(self, direct_list, swapped_list, p):
        fs, nfft, l, d, c = p['fs'], p['nfft'], p['l'], p['d'], p['c']
        n = min([nfft] + [x.shape[1] for x in direct_list + swapped_list])
        f, d11, d22, d12 = self._avg(direct_list, fs, n)
        _, s11, s22, s12 = self._avg(swapped_list, fs, n)
        Hd = d12 / (d11 + 1e-12)
        Hs = s12 / (s11 + 1e-12)
        H = np.sqrt(np.abs(Hd) / (np.abs(Hs) + 1e-12)) * np.exp(1j * np.angle(Hd * np.conj(Hs)) / 2)
        gd = np.abs(d12) ** 2 / (d11 * d22 + 1e-12)
        gs = np.abs(s12) ** 2 / (s11 * s22 + 1e-12)
        gam = np.clip(np.minimum(gd, gs), 0, 1)
        m = (f > 0) & (f <= 4000)
        f, H, gam = f[m], H[m], gam[m]
        k = 2 * np.pi * f / c
        x1 = l + d
        HI, HR = np.exp(-1j * k * d), np.exp(1j * k * d)
        R = (H - HI) / (HR - H + 1e-12) * np.exp(2j * k * x1)
        z = (1 + R) / (1 - R + 1e-12)
        alpha = np.clip(1 - np.abs(R) ** 2, 0, 1)
        fo, ft = np.array(self.OCT_IS), np.array(self.THIRD)
        ao = self._band(f, alpha, fo, 1)
        at = self._band(f, alpha, ft, 3)
        mpe = mape = None
        ref = p.get('ref_curve')
        if ref is not None and len(ref) > 1:
            r = np.interp(fo, ref[:, 0], ref[:, 1])
            e = (ao - r) / (np.abs(r) + 1e-12) * 100
            mpe, mape = np.nanmean(e), np.nanmean(np.abs(e))
        return dict(f=f, gamma2_crit=gam, z=z, alpha=alpha, f_oct=fo, alpha_oct=ao, f_third=ft,
                    alpha_third=at, mpe=mpe, mape=mape, ref=ref)

    def process_intensity(self, direct_list, swapped_list, p):
        fs = int(p.get('fs', 16384))
        nfft = int(p.get('nfft', 4096))
        d = float(p.get('d', 0.01))
        rho = float(p.get('rho', 1.225))
        l_cube = float(p.get('l_cube', 0.5))
        dr = float(p.get('dr', 0.1))

        direct_data = np.hstack(direct_list)
        swapped_data = np.hstack(swapped_list)
        
        p1, p2 = direct_data[0], direct_data[1]
        p1s, p2s = swapped_data[0], swapped_data[1]

        f, G11 = csd(p1, p1, fs=fs, window='hann', nperseg=nfft)
        _, G22 = csd(p2, p2, fs=fs, window='hann', nperseg=nfft)
        _, G12 = csd(p1, p2, fs=fs, window='hann', nperseg=nfft)
        
        _, G11s = csd(p1s, p1s, fs=fs, window='hann', nperseg=nfft)
        _, G22s = csd(p2s, p2s, fs=fs, window='hann', nperseg=nfft)
        _, G12s = csd(p1s, p2s, fs=fs, window='hann', nperseg=nfft)

        G11_corr = (G11 + G11s) / 2.0
        G22_corr = (G22 + G22s) / 2.0
        G12_corr = np.sqrt(G12 * np.conj(G12s)) 
        
        coe_1 = np.abs(G12)**2 / (G11 * G22 + 1e-12)
        coe_s = np.abs(G12s)**2 / (G11s * G22s + 1e-12)
        coe_corr = (coe_1 + coe_s) / 2.0
        fase_g12_corr = np.angle(G12_corr, deg=True)

        df = f[1] - f[0]
        w = 2 * np.pi * f
        w[0] = np.finfo(float).eps 
        
        I = np.imag(G12_corr) / (rho * d * w)
        I[f < 15] = 0 
        I_bin = I * df 

        f_centre = np.array([20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 
                             500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 
                             6300, 8000])
        f_min = f_centre / (2**(1/6))
        f_max = f_centre * (2**(1/6))
        
        I_oct = np.zeros(len(f_centre))
        for i in range(len(f_centre)):
            idx = (f >= f_min[i]) & (f < f_max[i])
            if np.any(idx):
                I_oct[i] = np.sum(I_bin[idx])
            else:
                I_oct[i] = self.I0
                
        spl = 10 * np.log10(G11_corr / (self.P0**2) + 1e-12)
        I_db = 10 * np.log10(np.abs(I_bin) / self.I0 + 1e-12)
        
        S = 4 * ((0.5 * l_cube + dr)**2 + 2 * (0.5 * l_cube + dr) * (l_cube + dr))
        Lw = 10 * np.log10(np.abs(I_oct) / self.I0 + 1e-12) + 10 * np.log10(S)
        
        I_total = np.sum(I_oct)
        Lw_total = 10 * np.log10(np.abs(I_total) / self.I0 + 1e-12) + 10 * np.log10(S)

        return {
            'f': f,
            'spl': spl,
            'I_db': I_db,
            'gamma2': coe_corr,
            'phase': fase_g12_corr,
            'f_oct': f_centre,
            'Lw': Lw,
            'Lw_total': Lw_total,
            'S': S
        }

class DAQWorker(QThread):
    data = pyqtSignal(np.ndarray)
    recorded = pyqtSignal(np.ndarray)
    error = pyqtSignal(str)

    def __init__(self, p):
        super().__init__()
        self.fs = int(p.get('fs', 16384))
        self.chunk_size = int(p.get('chunk', 4096))
        self.use_mock = p.get('mock', False)
        self.device_name = p.get('device', None)
        
        # Lê o número total de amostras que a interface pediu (rec_n)
        self.total_samples = p.get('rec_n')
        
        self.running = False
        # Se a interface pedir para gravar (rec_n não for None), ativa a gravação
        self.is_recording = (self.total_samples is not None)
        self.record_buffer = []
        self.samples_recorded = 0

    def _handle_recording(self, chunk):
        if self.is_recording:
            self.record_buffer.append(chunk)
            self.samples_recorded += chunk.shape[1]
            
            if self.samples_recorded >= self.total_samples:
                self.is_recording = False
                try:
                    full_record = np.hstack(self.record_buffer)[:, :self.total_samples]
                    self.recorded.emit(full_record)
                except Exception as e:
                    self.error.emit(f"Erro ao processar bloco: {str(e)}")
                finally:
                    self.record_buffer = []
                    # ENCERRA A THREAD AO CONCLUIR PARA DESTRAVAR OS BOTÕES
                    self.running = False 

    def run(self):
        self.running = True
        if self.use_mock:
            t_total = 0
            while self.running:
                t = np.arange(t_total, t_total + self.chunk_size) / self.fs
                sig1 = 0.5 * np.sin(2 * np.pi * 1000 * t) + np.random.normal(0, 0.05, self.chunk_size)
                sig2 = 0.5 * np.sin(2 * np.pi * 1000 * t + 0.1) + np.random.normal(0, 0.05, self.chunk_size)
                chunk = np.vstack((sig1, sig2))
                
                self.data.emit(chunk)
                self._handle_recording(chunk)
                
                t_total += self.chunk_size
                self.msleep(int(1000 * self.chunk_size / self.fs))
        else:
            try:
                import sounddevice as sd
                channels = 2
                try:
                    sd.check_input_settings(channels=channels, samplerate=self.fs)
                except Exception:
                    channels = 1 

                def audio_callback(indata, frames, time_info, status):
                    data_in = indata.T.copy() 
                    if channels == 1:
                        data_in = np.vstack((data_in, data_in))
                    self.data.emit(data_in)
                    self._handle_recording(data_in)

                with sd.InputStream(samplerate=self.fs, channels=channels, 
                                    blocksize=self.chunk_size, callback=audio_callback):
                    while self.running:
                        self.msleep(100)
            except Exception as e:
                self.error.emit(f"Erro na captura de áudio: {str(e)}")

    def stop(self):
        self.running = False
        self.wait()

"""
class DAQWorker(QThread):
    data = pyqtSignal(np.ndarray)
    recorded = pyqtSignal(np.ndarray)
    error = pyqtSignal(str)
    PB = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    PA = [1.0, -2.494956002, 2.017265875, -0.522189400]

    def __init__(self, p):
        super().__init__()
        self.p = p
        self._go = True
        self._rec = []
        self._n = 0
        self.n_rec = p.get('rec_n')

    def stop(self):
        self._go = False

    def _emit(self, x):
        self.data.emit(x)
        if self.n_rec:
            self._rec.append(x)
            self._n += x.shape[1]
            if self._n >= self.n_rec:
                self.recorded.emit(np.concatenate(self._rec, axis=1)[:, :self.n_rec])
                self._go = False

    def run(self):
        try:
            if HAS_DAQ and not self.p['mock']:
                self._daq()
            else:
                self._mock()
        except Exception as e:
            self.error.emit(str(e))

    def _daq(self):
        fs, ch = self.p['fs'], self.p['chunk']
        with nidaqmx.Task() as t:
            t.ai_channels.add_ai_voltage_chan(self.p['device'])
            t.timing.cfg_samp_clk_timing(fs, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=ch * 8)
            t.start()
            while self._go:
                x = np.array(t.read(number_of_samples_per_channel=ch, timeout=10.0), dtype=float).reshape(2, -1)
                self._emit(x)

    def _mock(self):
        p = self.p
        fs, ch, c = p['fs'], p['chunk'], p['c']
        x1, x2 = p['l'] + p['d'], p['l']
        kd = max(1, round(p['d'] / c * fs))
        if p['mode'] == 'A':
            k1, k2, r = round(2 * x1 / c * fs), round((x1 + x2) / c * fs), 0.5
        else:
            k1 = k2 = 0
            r = 0.0
        mx = max(kd, k1, k2) + 1
        hist, zi, n = np.zeros(mx), np.zeros(3), 0
        while self._go:
            pink, zi = lfilter(self.PB, self.PA, np.random.randn(ch) * 0.15, zi=zi)
            t = (n + np.arange(ch)) / fs
            n += ch
            src = pink + 0.28 * (np.sin(2 * np.pi * 1000 * t) + 0.02 * np.sin(2 * np.pi * 2000 * t))
            ext = np.concatenate([hist, src])
            hist = ext[-mx:]

            def sh(k):
                return ext[mx - k: mx - k + ch]

            pa = src + r * sh(k1)
            pb = sh(kd) + r * sh(k2)
            if p['swapped']:
                pa, pb = pb, pa
            out = np.vstack([pa, 1.04 * pb]) + np.random.randn(2, ch) * 0.003
            self._emit(out)
            self.msleep(int(1000 * ch / fs))
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Acústica: Absorção In Situ (Takahashi) & Intensidade Sonora (Fahy)")
        self.resize(1400, 850)
        self.proc = AcousticProcessor()
        self.worker = None
        self.takes = []
        self.cur = ('D', 0.0)
        self.ref = None
        self.res = None
        self.res_mode = 'A'
        self.fs_run = 16384
        self.buf = np.zeros((2, 32768))
        self.filled = 0
        tabs = QTabWidget()
        self.setCentralWidget(tabs)
        tabs.addTab(self.build_tab1(), "Calibração, Aquisição & Swapping")
        tabs.addTab(self.build_tab2(), "Pós-Processamento e Resultados")
        self.on_mode()

    def build_tab1(self):
        w = QWidget()
        h = QHBoxLayout(w)
        left = QWidget()
        lv = QVBoxLayout(left)
        g1 = QGroupBox("Configuração")
        f = QFormLayout(g1)
        self.cb_mode = row(f, "Modo", QComboBox())
        self.cb_mode.addItems(["Modo A: Absorção In Situ [Side-by-Side]", "Modo B: Intensidade Sonora [Face-to-Face]"])
        self.cb_mode.currentIndexChanged.connect(self.on_mode)
        self.ck_sim = row(f, "", QCheckBox("Modo Simulação (Mock DAQ)"))
        self.ck_sim.setChecked(True)
        if not HAS_DAQ:
            self.ck_sim.setEnabled(False)
        self.ed_dev = row(f, "Dispositivo", QLineEdit("cDAQ1Mod1/ai0:1"))
        self.sp_fs = row(f, "fs (Hz)", QSpinBox())
        self.sp_fs.setRange(1000, 100000)
        self.sp_fs.setValue(16384)
        self.cb_nfft = row(f, "N_FFT", QComboBox())
        self.cb_nfft.addItems(["1024", "2048", "4096", "8192", "16384"])
        self.cb_nfft.setCurrentText("4096")
        self.sp_dur = row(f, "Duração", dsb(10, 0.5, 600, 1, 1, " s"))
        self.sp_l = row(f, "l (m)", dsb(0.05, 0, 10, 4, 0.01))
        self.sp_d = row(f, "d (m)", dsb(0.05, 0.001, 10, 4, 0.01))
        self.sp_c = row(f, "c (m/s)", dsb(343, 100, 2000, 1, 1))
        self.sp_rho = row(f, "rho (kg/m³)", dsb(1.21, 0.1, 10, 3, 0.01))
        self.sp_lc = row(f, "l_cube (m)", dsb(0.5, 0.01, 10, 3, 0.05))
        self.sp_dr = row(f, "dr (m)", dsb(0.1, 0, 10, 3, 0.01))
        lv.addWidget(g1)

        g2 = QGroupBox("Calibração (1000 Hz @ 114 dB) & Swapping")
        v = QVBoxLayout(g2)
        f2 = QFormLayout()
        self.sp_s1 = row(f2, "Sensibilidade Mic 1", dsb(20.96, 0.001, 1e5, 3, 0.1, " mV/Pa"))
        self.lb_thd1 = row(f2, "THD Mic 1", QLabel("-- %"))
        self.sp_s2 = row(f2, "Sensibilidade Mic 2", dsb(21.82, 0.001, 1e5, 3, 0.1, " mV/Pa"))
        self.lb_thd2 = row(f2, "THD Mic 2", QLabel("-- %"))
        v.addLayout(f2)
        hb = QHBoxLayout()
        hb.addWidget(btn("Calibrar Mic 1", lambda: self.cal(0)))
        hb.addWidget(btn("Calibrar Mic 2", lambda: self.cal(1)))
        v.addLayout(hb)
        self.bt_mon = btn("Iniciar Monitoramento", self.toggle_mon)
        self.bt_d = btn("Gravar Tomada DIRETA (Mic1-Mic2)", lambda: self.rec('D'))
        self.bt_s = btn("Gravar Tomada TROCADA/SWAPPED (Mic2-Mic1)", lambda: self.rec('S'))
        for b in (self.bt_mon, self.bt_d, self.bt_s):
            v.addWidget(b)
        self.lst = QListWidget()
        self.lst.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        v.addWidget(self.lst)
        hb2 = QHBoxLayout()
        hb2.addWidget(btn("Remover Selecionada", self.rm_sel))
        hb2.addWidget(btn("Limpar Tudo", self.clear_all))
        v.addLayout(hb2)
        v.addWidget(btn("Salvar Brutos (.npz)", self.save_npz))
        lv.addWidget(g2)
        lv.addStretch(1)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setWidget(left)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setFixedWidth(440)
        h.addWidget(sc)

        right = QVBoxLayout()
        self.lb_alert = QLabel("Sem aquisição")
        self.lb_alert.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_alert(None)
        right.addWidget(self.lb_alert)
        self.pw1 = pg.PlotWidget(title="Sinais no tempo")
        self.pw1.addLegend()
        self.pw1.showGrid(x=True, y=True)
        self.pw1.setLabel('bottom', 'Tempo (s)')
        self.pw1.setLabel('left', 'Pressão (Pa)')
        self.cv1 = self.pw1.plot(pen=pg.mkPen('b', width=1), name='p1(t)')
        self.cv2 = self.pw1.plot(pen=pg.mkPen('r', width=1), name='p2(t)')
        self.pw2 = pg.PlotWidget(title="FFT em tempo real")
        self.pw2.addLegend()
        self.pw2.showGrid(x=True, y=True)
        self.pw2.setLabel('bottom', 'Frequência (Hz)')
        self.pw2.setLabel('left', 'Nível (dB re 20 µPa)')
        self.pw2.setXRange(0, 8000)
        self.cf1 = self.pw2.plot(pen=pg.mkPen('b', width=1), name='Mic 1')
        self.cf2 = self.pw2.plot(pen=pg.mkPen('r', width=1), name='Mic 2')
        right.addWidget(self.pw1, 1)
        right.addWidget(self.pw2, 1)
        h.addLayout(right, 1)
        return w

    def build_tab2(self):
        w = QWidget()
        v = QVBoxLayout(w)
        hb = QHBoxLayout()
        hb.addWidget(btn("Executar Processamento (Conforme Modo)", self.run_proc))
        hb.addWidget(btn("Carregar Referência (.csv)", self.load_ref))
        hb.addWidget(btn("Exportar Resultados (.csv)", self.export))
        self.lb_status = QLabel("Status: aguardando processamento")
        hb.addWidget(self.lb_status, 1)
        v.addLayout(hb)
        self.fig = Figure(figsize=(8, 9), constrained_layout=True)
        self.canvas = FigureCanvasQTAgg(self.fig)
        v.addWidget(NavigationToolbar2QT(self.canvas, self))
        v.addWidget(self.canvas, 1)
        return w

    def mode(self):
        return 'A' if self.cb_mode.currentIndex() == 0 else 'B'

    def on_mode(self):
        a = self.mode() == 'A'
        self.sp_l.setEnabled(a)
        self.sp_lc.setEnabled(not a)
        self.sp_dr.setEnabled(not a)

    def sens(self):
        return np.array([self.sp_s1.value(), self.sp_s2.value()]) * 1e-3

    def params(self):
        return dict(fs=self.sp_fs.value(), nfft=int(self.cb_nfft.currentText()), l=self.sp_l.value(),
                    d=self.sp_d.value(), c=self.sp_c.value(), rho=self.sp_rho.value(),
                    l_cube=self.sp_lc.value(), dr=self.sp_dr.value(), ref_curve=self.ref)

    def set_alert(self, ex):
        if ex is None:
            col, txt = "#757575", "Sem aquisição"
        elif ex > 10:
            col, txt = "#c62828", f"TRANSIENTE: pico {ex:.1f} dB acima do RMS"
        else:
            col, txt = "#2e7d32", f"Sinal OK (pico {ex:.1f} dB acima do RMS)"
        self.lb_alert.setText(txt)
        self.lb_alert.setStyleSheet(f"background:{col};color:white;font-weight:bold;padding:6px;")

    def start(self, rec_n=None, swapped=False):
        fs = self.sp_fs.value()
        self.fs_run = fs
        self.buf = np.zeros((2, 32768))
        self.filled = 0
        p = dict(mock=self.ck_sim.isChecked() or not HAS_DAQ, device=self.ed_dev.text(), fs=fs,
                 chunk=max(256, fs // 8), mode=self.mode(), l=self.sp_l.value(), d=self.sp_d.value(),
                 c=self.sp_c.value(), rec_n=rec_n, swapped=swapped)
        w = DAQWorker(p)
        w.data.connect(self.on_chunk)
        w.recorded.connect(self.on_recorded)
        w.error.connect(self.on_error)
        w.finished.connect(lambda w=w: self.on_finished(w))
        self.worker = w
        recording = rec_n is not None
        self.bt_d.setEnabled(not recording)
        self.bt_s.setEnabled(not recording)
        self.bt_mon.setEnabled(not recording)
        self.bt_mon.setText("Parar Monitoramento" if not recording else "Gravando...")
        w.start()

    def stop_worker(self):
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(5000)

    def toggle_mon(self):
        if self.worker is not None and self.worker.isRunning():
            self.stop_worker()
        else:
            self.start()

    def rec(self, kind):
        self.stop_worker()
        dur = self.sp_dur.value()
        self.cur = (kind, dur)
        self.statusBar().showMessage(f"Gravando tomada {'DIRETA' if kind == 'D' else 'TROCADA'} ({dur:g} s)...")
        self.start(rec_n=int(self.sp_fs.value() * dur), swapped=(kind == 'S'))

    def on_finished(self, w):
        if w is not self.worker:
            return
        for b in (self.bt_d, self.bt_s, self.bt_mon):
            b.setEnabled(True)
        self.bt_mon.setText("Iniciar Monitoramento")

    def on_error(self, msg):
        QMessageBox.critical(self, "Erro de aquisição", msg)

    def on_recorded(self, data):
        # self.cur armazena 'D' (Direta) ou 'S' (Trocada) e o tempo
        kind, dur = self.cur 
        
        if kind == 'D':
            # Guarda no formato de dicionário exigido pelas funções de processamento
            self.takes.append({'k': 'D', 'x': data, 'fs': self.fs_run, 'label': f"Direta ({dur}s)"})
            self.lst.addItem(f"Direta #{len(self.takes)} ({dur}s)")
        else:
            self.takes.append({'k': 'S', 'x': data, 'fs': self.fs_run, 'label': f"Trocada ({dur}s)"})
            self.lst.addItem(f"Trocada #{len(self.takes)} ({dur}s)")
            
        # A reativação visual dos botões já é gerida pela função on_finished()
        print("Gravação finalizada e guardada na memória!")

    def on_chunk(self, a):
        n = a.shape[1]
        self.buf = np.roll(self.buf, -n, axis=1)
        self.buf[:, -n:] = a
        self.filled = min(self.filled + n, self.buf.shape[1])
        fs = self.fs_run
        s = self.sens()[:, None]
        nt = int(0.04 * fs)
        y = self.buf[:, -nt:] / s
        t = np.arange(nt) / fs
        self.cv1.setData(t, y[0])
        self.cv2.setData(t, y[1])
        nf = int(self.cb_nfft.currentText())
        x = self.buf[:, -nf:] / s
        w = windows.hann(nf, sym=False)
        X = np.abs(np.fft.rfft(x * w, axis=1)) * 2 / (w.sum() + 1e-12) / np.sqrt(2)
        db = 20 * np.log10(X / 20e-6 + 1e-12)
        fr = np.fft.rfftfreq(nf, 1 / fs)
        m = fr <= min(8000, fs / 2)
        self.cf1.setData(fr[m], db[0][m])
        self.cf2.setData(fr[m], db[1][m])
        rms = np.sqrt(np.mean((self.buf[:, -min(self.filled, fs):] / s) ** 2))
        pk = np.max(np.abs(a / s))
        self.set_alert(20 * np.log10(pk / (rms + 1e-12) + 1e-12))

    def cal(self, i):
        if self.filled < 2048:
            QMessageBox.warning(self, "Calibração", "Inicie o monitoramento e adquira um bloco antes de calibrar.")
            return
        sig = self.buf[i, -self.filled:]
        sens, thd = self.proc.calibrate_channel(sig, self.fs_run)
        (self.sp_s1, self.sp_s2)[i].setValue(sens)
        (self.lb_thd1, self.lb_thd2)[i].setText(f"{thd:.2f} %")

    def rm_sel(self):
        r = self.lst.currentRow()
        if r >= 0:
            self.takes.pop(r)
            self.lst.takeItem(r)

    def clear_all(self):
        self.takes.clear()
        self.lst.clear()

    def save_npz(self):
        if not self.takes:
            QMessageBox.warning(self, "Salvar", "Nenhuma tomada na memória.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Salvar brutos", "brutos.npz", "NumPy (*.npz)")
        if path:
            d = {f"{t['k']}_{i}": t['x'] for i, t in enumerate(self.takes)}
            np.savez(path, fs=self.takes[0]['fs'], sens_mv_pa=[self.sp_s1.value(), self.sp_s2.value()],
                     labels=np.array([t['label'] for t in self.takes]), **d)

    def load_ref(self):
        path, _ = QFileDialog.getOpenFileName(self, "Carregar referência", "", "CSV (*.csv *.txt)")
        if not path:
            return
        a = None
        for dl in (',', ';'):
            for sk in (0, 1):
                try:
                    a = np.loadtxt(path, delimiter=dl, skiprows=sk, usecols=(0, 1))
                    break
                except Exception:
                    a = None
            if a is not None:
                break
        if a is None or a.ndim != 2:
            QMessageBox.warning(self, "Referência", "Falha ao ler CSV (colunas: freq, alpha).")
            return
        self.ref = a[np.argsort(a[:, 0])]
        self.lb_status.setText(f"Referência carregada ({len(self.ref)} pontos)")

    def run_proc(self):
        D = [t for t in self.takes if t['k'] == 'D']
        S = [t for t in self.takes if t['k'] == 'S']
        if not D or not S:
            QMessageBox.warning(self, "Processamento", "São necessárias ao menos uma tomada DIRETA e uma TROCADA.")
            return
        s = self.sens()[:, None]
        p = self.params()
        p['fs'] = D[0]['fs']
        mode = self.mode()
        try:
            dl, sl = [t['x'] / s for t in D], [t['x'] / s for t in S]
            r = self.proc.process_in_situ(dl, sl, p) if mode == 'A' else self.proc.process_intensity(dl, sl, p)
        except Exception as e:
            QMessageBox.critical(self, "Erro no processamento", str(e))
            return
        self.res, self.res_mode = r, mode
        if mode == 'A':
            if r['mpe'] is None:
                self.lb_status.setText("Processado (sem referência: MPE/MAPE indisponíveis)")
            else:
                self.lb_status.setText(f"MPE = {r['mpe']:.2f} %  |  MAPE = {r['mape']:.2f} %")
        else:
            self.lb_status.setText(f"Lw total = {r['Lw_total']:.1f} dB  |  S = {r['S']:.3f} m²")
        self.draw()

    def draw(self):
        r = self.res
        self.fig.clear()
        a1, a2, a3 = self.fig.subplots(3, 1)
        if self.res_mode == 'A':
            f = r['f']
            a1.plot(f, r['gamma2_crit'], 'b')
            a1.axhline(0.9, ls='--', c='r', label='0,9')
            a1.set(ylim=(0, 1.05), xlim=(0, 4000), ylabel='γ² crítica', title='Coerência crítica')
            a1.legend()
            z = r['z']
            a2.plot(f, z.real, label='Re(z)')
            a2.plot(f, z.imag, label='Im(z)')
            lim = max(2.0, 1.2 * np.percentile(np.abs(np.r_[z.real, z.imag]), 95))
            a2.set(ylim=(-lim, lim), xlim=(0, 4000), ylabel='z/ρc', title='Impedância normalizada')
            a2.legend()
            a3.set_xscale('log')
            fo = r['f_oct']
            a3.bar(fo, np.nan_to_num(r['alpha_oct']), width=fo * 0.3, alpha=0.6, label='1/1 oitava')
            a3.plot(r['f_third'], r['alpha_third'], 'go-', ms=4, label='1/3 oitava')
            if r['ref'] is not None:
                a3.plot(r['ref'][:, 0], r['ref'][:, 1], 'k--s', ms=4, label='Referência')
            a3.set_xticks(fo)
            a3.set_xticklabels([str(int(x)) for x in fo])
            a3.minorticks_off()
            a3.set(ylim=(0, 1.05), xlabel='Frequência (Hz)', ylabel='α', title='Absorção sonora')
            a3.legend()
        else:
            f = r['f']
            m = (f >= 20) & (f <= 8000)
            a1.semilogx(f[m], r['spl'][m], label='SPL (dB re 20 µPa)')
            a1.semilogx(f[m], r['I_db'][m], label='|I| (dB re 1 pW/m²)')
            a1.set(ylabel='dB', title='SPL e Intensidade Sonora')
            a1.legend()
            a2.semilogx(f[m], r['gamma2'][m], 'b')
            a2.set(ylim=(0, 1.05), ylabel='γ²', title='Coerência e fase da CSD')
            b = a2.twinx()
            b.semilogx(f[m], r['phase'][m], 'r', alpha=0.6)
            b.set_ylabel('Fase (graus)', color='r')
            fo = r['f_oct']
            a3.bar(range(len(fo)), r['Lw'], width=0.6)
            a3.set_xticks(range(len(fo)))
            a3.set_xticklabels([str(int(x)) for x in fo])
            a3.set(xlabel='Banda de oitava (Hz)', ylabel='Lw (dB re 1 pW)', title='Potência sonora')
        for a in (a1, a2, a3):
            a.grid(True, alpha=0.3)
        self.canvas.draw_idle()

    def export(self):
        if not self.res:
            QMessageBox.warning(self, "Exportar", "Execute o processamento primeiro.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar resultados", "resultados.csv", "CSV (*.csv)")
        if not path:
            return
        r = self.res
        with open(path, 'w', newline='') as fh:
            w = csv.writer(fh)
            if self.res_mode == 'A':
                w.writerow(['f_Hz', 'gamma2_crit', 'Re_z', 'Im_z', 'alpha'])
                w.writerows(np.column_stack([r['f'], r['gamma2_crit'], r['z'].real, r['z'].imag, r['alpha']]).tolist())
                w.writerow([])
                w.writerow(['banda_1/1_Hz', 'alpha_1/1'])
                w.writerows(np.column_stack([r['f_oct'], r['alpha_oct']]).tolist())
                w.writerow([])
                w.writerow(['banda_1/3_Hz', 'alpha_1/3'])
                w.writerows(np.column_stack([r['f_third'], r['alpha_third']]).tolist())
                if r['mpe'] is not None:
                    w.writerow([])
                    w.writerow(['MPE_%', r['mpe']])
                    w.writerow(['MAPE_%', r['mape']])
            else:
                w.writerow(['f_Hz', 'SPL_dB', 'I_dB', 'gamma2', 'fase_graus'])
                w.writerows(np.column_stack([r['f'], r['spl'], r['I_db'], r['gamma2'], r['phase']]).tolist())
                w.writerow([])
                w.writerow(['banda_oitava_Hz', 'Lw_dB'])
                w.writerows(np.column_stack([r['f_oct'], r['Lw']]).tolist())
                w.writerow(['Lw_total_dB', r['Lw_total']])

    def closeEvent(self, e):
        self.stop_worker()
        super().closeEvent(e)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())