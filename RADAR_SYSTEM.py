"""
╔══════════════════════════════════════════════════════════════╗
║     INTELLIGENT RADAR ENGINEERING SYSTEM  v3.0              ║
║     Professional Edition                                     ║
║     Arduino + Python  |  Real-Time Analysis + PDF Report    ║
╚══════════════════════════════════════════════════════════════╝
"""

# ── AUTO INSTALL ─────────────────────────────────────────────────
import subprocess, sys, os, time, urllib.request, zipfile, datetime
from io import BytesIO

def _pip(pkg):
    subprocess.check_call([sys.executable,'-m','pip','install',pkg,'-q'])

for _lib,_pkg in [('serial','pyserial'),('matplotlib','matplotlib'),
                  ('numpy','numpy'),('scipy','scipy'),('reportlab','reportlab')]:
    try: __import__(_lib)
    except ImportError:
        print(f'  Installing {_pkg}...')
        _pip(_pkg)

import serial, serial.tools.list_ports
import numpy as np
from scipy.ndimage import uniform_filter1d
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches

# ── PATHS ────────────────────────────────────────────────────────
BASE       = os.path.dirname(os.path.abspath(__file__))
TOOLS      = os.path.join(BASE,'tools')
CLI_EXE    = os.path.join(TOOLS,'arduino-cli.exe')
SKETCH_DIR = os.path.join(BASE,'radar_arduino')
SKETCH     = os.path.join(SKETCH_DIR,'radar_arduino.ino')
SETUP_FLAG = os.path.join(TOOLS,'.setup_v4')
REPORTS    = os.path.join(BASE,'reports')
os.makedirs(TOOLS,exist_ok=True)
os.makedirs(SKETCH_DIR,exist_ok=True)
os.makedirs(REPORTS,exist_ok=True)

# ── CONFIG ───────────────────────────────────────────────────────
BAUD       = 9600
MAX_R      = 400        # cm
BUF        = 600        # rolling display window
MA_WIN     = 7          # moving average window
PLOT_EVERY = 2          # refresh every N samples

# ── THREAT PALETTE ───────────────────────────────────────────────
TC = {0:'#00E600', 1:'#FFE000', 2:'#FF7700', 3:'#FF1111'}
TL = {0:'SAFE', 1:'WARNING', 2:'DANGER', 3:'CRITICAL'}

# ── SESSION BUFFERS ──────────────────────────────────────────────
B = {k:[] for k in ['ang','dst','dst_f','t','x','y','thr','rate']}
ALL = {k:[] for k in ['ang','dst','dst_f','t','x','y','thr','rate']}
session_mode = 'usb'

# ================================================================
#  KALMAN FILTER
# ================================================================
class Kalman:
    def __init__(self, q=0.08, r=2.0):
        self.q=q; self.r=r; self.p=1.0; self.x=None
    def update(self, z):
        if self.x is None: self.x=z; return z
        self.p += self.q
        k = self.p/(self.p+self.r)
        self.x += k*(z-self.x)
        self.p  = (1-k)*self.p
        return self.x

kalman = Kalman()

# ================================================================
#  ARDUINO SKETCH  (Advanced — noise-filtered, USB + Bluetooth)
# ================================================================
ARDUINO_CODE = """\
#include <Servo.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <SoftwareSerial.h>

#define TRIG      9
#define ECHO      10
#define SERVO_PIN 6
#define BUZZ      8
#define BT_RX     2
#define BT_TX     3

Servo             srv;
LiquidCrystal_I2C lcd(0x27,16,2);
SoftwareSerial    bt(BT_RX,BT_TX);

int  angle=0, dir=1;
const int SAMPLES=3;

float readDist(){
    float s=0; int n=0;
    for(int i=0;i<SAMPLES;i++){
        digitalWrite(TRIG,LOW);  delayMicroseconds(2);
        digitalWrite(TRIG,HIGH); delayMicroseconds(10);
        digitalWrite(TRIG,LOW);
        long d=pulseIn(ECHO,HIGH,25000UL);
        if(d>0){s+=d*0.0343f/2.0f; n++;}
        delay(4);
    }
    return n?s/n:400.0f;
}

String threat(float d){
    if(d>150) return "SAFE";
    if(d>100) return "WARNING";
    if(d>50)  return "DANGER";
    return "CRITICAL";
}

void buzz(String t){
    if(t=="WARNING")  tone(BUZZ,500,80);
    else if(t=="DANGER")   tone(BUZZ,1200,160);
    else if(t=="CRITICAL") tone(BUZZ,2800,350);
    else noTone(BUZZ);
}

void send(int a,float d,unsigned long ms){
    String s=String(a)+","+String(d,2)+","+String(ms);
    Serial.println(s);
    bt.println(s);
}

void setup(){
    Serial.begin(9600); bt.begin(9600);
    srv.attach(SERVO_PIN); srv.write(0);
    pinMode(TRIG,OUTPUT); pinMode(ECHO,INPUT); pinMode(BUZZ,OUTPUT);
    lcd.init(); lcd.backlight();
    lcd.setCursor(1,0); lcd.print("RADAR  v3.0");
    lcd.setCursor(0,1); lcd.print("USB + Bluetooth");
    delay(2000); lcd.clear();
}

void loop(){
    srv.write(angle); delay(20);
    float d=readDist();
    String t=threat(d);
    send(angle,d,millis());
    lcd.setCursor(0,0);
    lcd.print("A:"); lcd.print(angle);
    lcd.print((char)223);
    lcd.print(" D:");
    lcd.print((int)d); lcd.print("cm  ");
    lcd.setCursor(0,1);
    lcd.print(t); lcd.print("          ");
    buzz(t);
    angle+=dir*2;
    if(angle>=180){angle=180;dir=-1;}
    if(angle<=0)  {angle=0;  dir= 1;}
}
"""

# ================================================================
#  BOOT
# ================================================================
def boot():
    os.system('cls')
    print("""
\033[96m  ██████╗  █████╗ ██████╗  █████╗ ██████╗
  ██╔══██╗██╔══██╗██╔══██╗██╔══██╗██╔══██╗
  ██████╔╝███████║██║  ██║███████║██████╔╝
  ██╔══██╗██╔══██║██║  ██║██╔══██║██╔══██╗
  ██║  ██║██║  ██║██████╔╝██║  ██║██║  ██║
  ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝\033[0m
""")
    print('  \033[96m╔══════════════════════════════════════════════════════╗\033[0m')
    print('  \033[96m║\033[0m  INTELLIGENT RADAR ENGINEERING SYSTEM  \033[93mv3.0\033[0m          \033[96m║\033[0m')
    print('  \033[96m║\033[0m  Kalman Filter | Math Solver | PDF Report | BT/USB \033[96m║\033[0m')
    print('  \033[96m╚══════════════════════════════════════════════════════╝\033[0m')
    print('\n  Initializing',end='',flush=True)
    for _ in range(6): time.sleep(0.2); print('.',end='',flush=True)
    print('  \033[92mREADY\033[0m\n')

# ================================================================
#  CONNECTION MENU
# ================================================================
def choose_connection():
    print('  \033[96m╔══════════════════════════════════════════════╗\033[0m')
    print('  \033[96m║\033[0m           CONNECTION MODE                   \033[96m║\033[0m')
    print('  \033[96m╠══════════════════════════════════════════════╣\033[0m')
    print('  \033[96m║\033[0m  [1]  USB Cable   — upload code + scan       \033[96m║\033[0m')
    print('  \033[96m║\033[0m  [2]  Bluetooth   — wireless scan            \033[96m║\033[0m')
    print('  \033[96m║\033[0m  [3]  Bluetooth wiring guide                 \033[96m║\033[0m')
    print('  \033[96m╚══════════════════════════════════════════════╝\033[0m')
    while True:
        c=input('  Choose [1/2/3] > ').strip()
        if c in ('1','2','3'): return c

def bt_guide():
    print("""
  HC-05 Wiring:
    VCC → 5V       GND → GND
    TX  → Pin 2    RX  → Pin 3 (via 1kΩ+2kΩ divider)

  Pair in Windows:
    Settings → Bluetooth → Add Device → HC-05
    Default PIN: 1234  or  0000
    Use the OUTGOING COM port after pairing.
""")
    input('  Enter to continue...')

# ================================================================
#  ARDUINO-CLI
# ================================================================
CLI_URL = 'https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Windows_64bit.zip'
BOARDS  = [
    ('arduino:avr:uno',                   'Arduino UNO'),
    ('arduino:avr:nano:cpu=atmega328old', 'Arduino NANO (old)'),
    ('arduino:avr:nano:cpu=atmega328',    'Arduino NANO'),
    ('arduino:avr:mega',                  'Arduino MEGA'),
]

def dl_cli():
    if os.path.exists(CLI_EXE): return True
    print('  Downloading arduino-cli (~25 MB, first time only)...')
    zp=os.path.join(TOOLS,'cli.zip')
    try:
        def hook(c,b,t):
            if t>0:
                pct=min(100,c*b/t*100)
                bar='█'*int(pct/5)+'░'*(20-int(pct/5))
                print(f'\r  [{bar}] {pct:.0f}%',end='',flush=True)
        urllib.request.urlretrieve(CLI_URL,zp,reporthook=hook)
        print()
        with zipfile.ZipFile(zp,'r') as z: z.extractall(TOOLS)
        os.remove(zp)
        return True
    except Exception as e:
        print(f'\n  [ERROR] {e}'); return False

def run_cli(*args):
    return subprocess.run([CLI_EXE]+list(args),capture_output=True,text=True)

def setup_cli():
    if os.path.exists(SETUP_FLAG): return True
    print('\n  Setting up Arduino (first time, ~200 MB)...\n')
    print('  [1/4] Updating index...', end='',flush=True)
    run_cli('core','update-index'); print(' OK')
    print('  [2/4] Installing AVR core...', end='',flush=True)
    run_cli('core','install','arduino:avr'); print(' OK')
    print('  [3/4] Installing Servo library...', end='',flush=True)
    run_cli('lib','install','Servo'); print(' OK')
    print('  [4/4] Installing LiquidCrystal I2C...', end='',flush=True)
    run_cli('lib','install','LiquidCrystal I2C'); print(' OK')
    with open(SETUP_FLAG,'w') as f: f.write('ok')
    return True

def find_usb():
    kw=['arduino','ch340','ch341','usb serial','ft232','cp210']
    for p in serial.tools.list_ports.comports():
        if any(k in (p.description or '').lower() or k in (p.manufacturer or '').lower() for k in kw):
            return p.device
    ports=serial.tools.list_ports.comports()
    return ports[0].device if ports else None

def find_bt():
    kw=['bluetooth','bthenum','hc-0','rfcomm']
    found=[p for p in serial.tools.list_ports.comports()
           if any(k in (p.description or '').lower() or k in (p.hwid or '').lower() for k in kw)]
    if not found: return None
    if len(found)==1: return found[0].device
    for i,p in enumerate(found): print(f'    [{i+1}] {p.device} — {p.description}')
    c=input('  Select > ').strip()
    try: return found[int(c)-1].device
    except: return None

def detect_board(port):
    for p in serial.tools.list_ports.comports():
        if p.device==port:
            d=(p.description or '').lower()
            if 'nano' in d: return BOARDS[1]
            if 'mega' in d: return BOARDS[3]
    return BOARDS[0]

def upload(port):
    with open(SKETCH,'w',encoding='utf-8') as f: f.write(ARDUINO_CODE)
    fqbn,name=detect_board(port)
    print(f'\n  Board : {name}  |  Port : {port}')
    print('  Compiling...',end='',flush=True)
    r=run_cli('compile','--fqbn',fqbn,SKETCH_DIR)
    if r.returncode!=0:
        for fqbn2,n2 in BOARDS[1:]:
            print(f'\n  Trying {n2}...',end='',flush=True)
            r=run_cli('compile','--fqbn',fqbn2,SKETCH_DIR)
            if r.returncode==0: fqbn=fqbn2; break
        else:
            print(f'\n  [ERROR]\n{r.stderr}'); return False
    print(' OK')
    print('  Uploading...',end='',flush=True)
    r=run_cli('upload','-p',port,'--fqbn',fqbn,SKETCH_DIR)
    if r.returncode!=0: print(f'\n  [ERROR]\n{r.stderr}'); return False
    print(' OK\n'); time.sleep(2); return True

# ================================================================
#  SIGNAL PROCESSING & MATH
# ================================================================
def moving_avg(arr, w=MA_WIN):
    if len(arr)<2: return arr[-1] if arr else 0.0
    n=min(w,len(arr))
    return float(np.mean(arr[-n:]))

def classify(dist, rate):
    if   dist>150: b=0
    elif dist>100: b=1
    elif dist> 50: b=2
    else:          b=3
    if rate<-20 and b<3: b+=1
    return b

def trig_math(r, theta_deg):
    rad=np.deg2rad(theta_deg)
    sv=np.sin(rad); cv=np.cos(rad)
    tv=np.tan(rad) if abs(cv)>1e-9 else np.inf
    x=r*cv; y=r*sv
    r_v=np.sqrt(x**2+y**2)
    a_v=np.degrees(np.arctan2(y,x))
    return dict(sin=sv,cos=cv,tan=tv,x=x,y=y,r_v=r_v,a_v=a_v)

def t_score(dist, rate):
    return min(100.0, max(0.0,100-(dist/MAX_R)*100)+max(0.0,min(30.0,-rate*1.5)))

# ================================================================
#  DASHBOARD
# ================================================================
def make_fig():
    fig=plt.figure(figsize=(20,10.5),facecolor='#080808')
    try: fig.canvas.manager.set_window_title('Intelligent Radar Engineering System v3.0')
    except: pass
    fig.text(0.5,0.978,
        '◈  INTELLIGENT RADAR ENGINEERING SYSTEM  v3.0  |  Real-Time Analysis Dashboard  ◈',
        ha='center',va='top',color='#00DDDD',fontsize=11,
        fontweight='bold',fontfamily='monospace')
    gs=gridspec.GridSpec(2,3,figure=fig,
        left=0.04,right=0.98,top=0.95,bottom=0.05,wspace=0.32,hspace=0.38)
    axes=[fig.add_subplot(gs[i//3,i%3]) for i in range(6)]
    for ax in axes:
        ax.set_facecolor('#0a0a0a')
        ax.tick_params(colors='#888',labelsize=7)
        for sp in ax.spines.values(): sp.set_edgecolor('#333')
        ax.grid(True,color='#1e1e1e',lw=0.7,linestyle='--')
    return fig,axes

def draw(axes):
    n=BUF
    an=np.array(B['ang'][-n:]); ds=np.array(B['dst'][-n:])
    df=np.array(B['dst_f'][-n:]); t=np.array(B['t'][-n:])
    xc=np.array(B['x'][-n:]);    yc=np.array(B['y'][-n:])
    th=np.array(B['thr'][-n:],dtype=int); rt=np.array(B['rate'][-n:])
    if len(an)<2: return

    cc=TC[th[-1]]; ptc=[TC[int(v)] for v in th]
    a1,a2,a3,a4,a5,a6=axes

    # ── 1: Polar ─────────────────────────────────────────────────
    a1.cla(); a1.set_facecolor('#0a0a0a'); a1.grid(True,color='#1a1a1a',lw=0.5,ls='--')
    θ=np.linspace(0,np.pi,300)
    for r,col in [(50,'#220000'),(100,'#221100'),(150,'#222200'),(200,'#0d1a0d'),(300,'#0a0a1a'),(MAX_R,'#151515')]:
        a1.fill_between(r*np.cos(θ),0,r*np.sin(θ),alpha=0.0)
        a1.plot(r*np.cos(θ),r*np.sin(θ),':',color='#2a2a2a',lw=0.6)
        a1.text(2,r+3,f'{r}',color='#444',fontsize=5.5,fontfamily='monospace')
    for a in range(0,181,30):
        ar=np.deg2rad(a)
        a1.plot([0,MAX_R*np.cos(ar)],[0,MAX_R*np.sin(ar)],':',color='#1c1c1c',lw=0.5)
        a1.text((MAX_R+22)*np.cos(ar),(MAX_R+22)*np.sin(ar),
                f'{a}°',color='#3a3a3a',fontsize=5.5,ha='center')
    # Trail with fade
    trail=min(80,len(an))
    for i in range(len(an)-trail,len(an)):
        alpha=0.15+(i-(len(an)-trail))/trail*0.7
        a1.scatter(ds[i]*np.cos(np.deg2rad(an[i])),
                   ds[i]*np.sin(np.deg2rad(an[i])),
                   c=ptc[i],s=12+alpha*10,alpha=alpha,zorder=3)
    # Beam
    xb=ds[-1]*np.cos(np.deg2rad(an[-1])); yb=ds[-1]*np.sin(np.deg2rad(an[-1]))
    a1.plot([0,xb],[0,yb],'-',color='#00aa00',lw=1.8,alpha=0.85)
    a1.scatter([xb],[yb],c=cc,s=80,zorder=6,edgecolors='w',linewidths=0.7)
    a1.scatter([0],[0],c='w',s=45,zorder=7)
    a1.set_xlim(-MAX_R,MAX_R); a1.set_ylim(-5,MAX_R+30)
    a1.set_title('POLAR RADAR VIEW',color='#00DDDD',fontweight='bold',fontsize=9,pad=4)
    a1.set_xlabel('X  (cm)',color='#888',fontsize=7); a1.set_ylabel('Y  (cm)',color='#888',fontsize=7)
    a1.tick_params(colors='#666',labelsize=6.5)

    # ── 2: Cartesian ─────────────────────────────────────────────
    a2.cla(); a2.set_facecolor('#0a0a0a'); a2.grid(True,color='#1a1a1a',lw=0.5,ls='--')
    a2.axhline(0,color='#2a2a2a',lw=0.8); a2.axvline(0,color='#2a2a2a',lw=0.8)
    a2.scatter(xc,yc,c=ptc,s=12,alpha=0.7)
    a2.scatter([xc[-1]],[yc[-1]],c=cc,s=80,zorder=5,edgecolors='w',linewidths=0.8)
    a2.set_xlim(-MAX_R,MAX_R); a2.set_ylim(0,MAX_R)
    a2.set_title('CARTESIAN TARGET MAP',color='#00DDDD',fontweight='bold',fontsize=9,pad=4)
    a2.set_xlabel('X = r·cos(θ)  [cm]',color='#888',fontsize=7)
    a2.set_ylabel('Y = r·sin(θ)  [cm]',color='#888',fontsize=7)
    a2.tick_params(colors='#666',labelsize=6.5)

    # ── 3: Distance vs Time ──────────────────────────────────────
    a3.cla(); a3.set_facecolor('#0a0a0a'); a3.grid(True,color='#1a1a1a',lw=0.5,ls='--')
    a3.fill_between(t,0,50,  color='#ff0000',alpha=0.06)
    a3.fill_between(t,50,100, color='#ff7700',alpha=0.06)
    a3.fill_between(t,100,150,color='#ffee00',alpha=0.05)
    a3.fill_between(t,150,MAX_R,color='#00ee00',alpha=0.03)
    a3.axhline(150,ls='--',color='#00aa00',lw=0.8,alpha=0.7)
    a3.axhline(100,ls='--',color='#ddcc00',lw=0.8,alpha=0.7)
    a3.axhline(50, ls='--',color='#ff6600',lw=0.8,alpha=0.7)
    # Raw signal (faint)
    a3.plot(t,ds,'-',color='#334455',lw=0.8,alpha=0.6,label='Raw')
    # Filtered signal
    a3.plot(t,df,'-',color='#00ccdd',lw=1.6,label='Filtered')
    # Confidence band
    if len(ds)>=5:
        std=float(np.std(ds[-20:]))
        a3.fill_between(t,df-std,df+std,color='#00ccdd',alpha=0.08)
    a3.scatter([t[-1]],[df[-1]],c=cc,s=55,zorder=5)
    a3.set_ylim(0,MAX_R)
    a3.set_title('DISTANCE vs TIME',color='#00DDDD',fontweight='bold',fontsize=9,pad=4)
    a3.set_xlabel('Time (s)',color='#888',fontsize=7); a3.set_ylabel('Distance (cm)',color='#888',fontsize=7)
    a3.legend(fontsize=6,facecolor='#111',labelcolor='#aaa',loc='upper right')
    a3.tick_params(colors='#666',labelsize=6.5)

    # ── 4: Angle vs Time ─────────────────────────────────────────
    a4.cla(); a4.set_facecolor('#0a0a0a'); a4.grid(True,color='#1a1a1a',lw=0.5,ls='--')
    a4.plot(t,an,'-',color='#aa55ff',lw=1.5)
    a4.scatter([t[-1]],[an[-1]],c='white',s=55,zorder=5)
    a4.set_ylim(-5,185); a4.set_yticks(range(0,181,30))
    a4.set_title('ANGLE vs TIME',color='#00DDDD',fontweight='bold',fontsize=9,pad=4)
    a4.set_xlabel('Time (s)',color='#888',fontsize=7); a4.set_ylabel('Angle (°)',color='#888',fontsize=7)
    a4.tick_params(colors='#666',labelsize=6.5)

    # ── 5: Threat vs Time ────────────────────────────────────────
    a5.cla(); a5.set_facecolor('#0a0a0a'); a5.grid(True,color='#1a1a1a',lw=0.5,ls='--')
    a5.fill_between(t,th,0,step='post',color=cc,alpha=0.08)
    a5.step(t,th,where='post',color='#cccccc',lw=1.1)
    a5.scatter(t,th,c=ptc,s=14,zorder=3,alpha=0.8)
    a5.scatter([t[-1]],[th[-1]],c=cc,s=70,zorder=5,edgecolors='w',linewidths=0.8)
    a5.set_ylim(-0.5,3.5); a5.set_yticks([0,1,2,3])
    a5.set_yticklabels(['SAFE','WARNING','DANGER','CRITICAL'],color='#aaa',fontsize=7)
    a5.set_title('THREAT LEVEL vs TIME',color='#00DDDD',fontweight='bold',fontsize=9,pad=4)
    a5.set_xlabel('Time (s)',color='#888',fontsize=7)
    a5.tick_params(colors='#666',labelsize=6.5)

    # ── 6: Live Math Solver ──────────────────────────────────────
    a6.cla(); a6.set_facecolor('#0a0a0a'); a6.axis('off')

    r_cur=float(df[-1]); a_cur=float(an[-1])
    m=trig_math(r_cur,a_cur)
    tv_s=f'{m["tan"]:8.5f}' if not np.isinf(m["tan"]) else '  undefined'
    ok_r='✓' if abs(m['r_v']-r_cur)<0.15 else '✗'
    ok_a='✓' if abs(m['a_v']-a_cur)<0.6 else '✗'
    dmin=float(np.min(df)); dmax=float(np.max(df))
    dstd=float(np.std(df)); dmean=float(np.mean(df))
    rt_cur=float(rt[-1])
    sc=t_score(r_cur,rt_cur)
    trend=float(np.mean(np.diff(df[-5:]))) if len(df)>=5 else 0.0
    beh='APPROACHING' if trend<-3 else('LEAVING' if trend>3 else 'STABLE')

    txt=(
        "╔══════════════════════════════╗\n"
        "║      LIVE MATH SOLVER        ║\n"
        "╚══════════════════════════════╝\n"
        "\n"
        f"  Given:  r = {r_cur:8.3f} cm\n"
        f"          θ = {a_cur:8.3f} °\n"
        "\n"
        f"  sin(θ) = {m['sin']:9.6f}\n"
        f"  cos(θ) = {m['cos']:9.6f}\n"
        f"  tan(θ) ={tv_s}\n"
        "\n"
        f"  x = r · cos(θ)\n"
        f"    = {r_cur:.3f} × {m['cos']:.5f}\n"
        f"    = {m['x']:9.4f} cm\n"
        "\n"
        f"  y = r · sin(θ)\n"
        f"    = {r_cur:.3f} × {m['sin']:.5f}\n"
        f"    = {m['y']:9.4f} cm\n"
        "\n"
        f"  sqrt(x²+y²) = {m['r_v']:.3f} cm {ok_r}\n"
        f"  atan2(y,x)  = {m['a_v']:.3f} ° {ok_a}\n"
        "\n"
        "──────────────────────────────\n"
        f"  Min / Max  : {dmin:.1f} / {dmax:.1f} cm\n"
        f"  Mean / σ   : {dmean:.1f} / {dstd:.2f} cm\n"
        f"  dD/dt      : {rt_cur:+.2f} cm/s\n"
        f"  Behavior   : {beh}\n"
        f"  Threat Scr : {sc:.1f} / 100\n"
        f"  Samples    : {len(df)}"
    )
    a6.text(0.03,0.99,txt,transform=a6.transAxes,va='top',
            color='#dddddd',fontfamily='monospace',fontsize=7.6,linespacing=1.38)
    a6.text(0.5,0.02,f'>>>  {TL[th[-1]]}  <<<',
            transform=a6.transAxes,ha='center',color=cc,
            fontfamily='monospace',fontsize=13,fontweight='bold')
    plt.draw(); plt.pause(0.001)

# ================================================================
#  PROFESSIONAL PDF REPORT
# ================================================================
def generate_report():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (SimpleDocTemplate,Paragraph,Spacer,
                                    Table,TableStyle,Image,HRFlowable,PageBreak)
    from reportlab.lib.enums import TA_CENTER,TA_LEFT,TA_RIGHT

    if len(ALL['dst'])<5: print('  [!] Not enough data.'); return

    now   = datetime.datetime.now()
    fname = os.path.join(REPORTS,f'radar_report_{now.strftime("%Y%m%d_%H%M%S")}.pdf')

    ang=np.array(ALL['ang']); dst=np.array(ALL['dst'])
    dsf=np.array(ALL['dst_f']); t=np.array(ALL['t'])
    xc=np.array(ALL['x']); yc=np.array(ALL['y'])
    thr=np.array(ALL['thr'],dtype=int); rt=np.array(ALL['rate'])

    dur   = float(t[-1]-t[0]) if len(t)>1 else 0.0
    dmin  = float(np.min(dsf)); dmax=float(np.max(dsf))
    dmean = float(np.mean(dsf)); dstd=float(np.std(dsf))
    thr_c = [int(np.sum(thr==i)) for i in range(4)]
    thr_p = [c/len(thr)*100 for c in thr_c]
    scores= [t_score(float(dsf[i]),float(rt[i])) for i in range(len(dsf))]
    max_sc= float(np.max(scores))
    diffs = np.diff(dsf)
    app_p = float(np.sum(diffs<-3)/max(len(diffs),1)*100)
    lv_p  = float(np.sum(diffs>3) /max(len(diffs),1)*100)
    st_p  = 100-app_p-lv_p
    dom_t = TL[int(np.bincount(thr).argmax())]

    print('\n  Generating PDF report',end='',flush=True)

    # ── Colors ───────────────────────────────────────────────────
    CYAN   = colors.Color(0,0.85,0.85)
    DGRAY  = colors.Color(0.07,0.07,0.07)
    MGRAY  = colors.Color(0.12,0.12,0.12)
    LGRAY  = colors.Color(0.3,0.3,0.3)
    CGREEN = colors.Color(0,0.8,0)
    CYELL  = colors.Color(0.95,0.85,0)
    CORANG = colors.Color(1,0.47,0)
    CRED   = colors.red
    TCOLORS= [CGREEN,CYELL,CORANG,CRED]

    W=A4[0]-3*cm

    def S(nm,sz=9,col=colors.white,bold=False,align=TA_LEFT,sb=4):
        return ParagraphStyle(nm,fontName='Courier-Bold' if bold else 'Courier',
                              fontSize=sz,textColor=col,spaceAfter=sb,alignment=align,
                              leading=sz*1.35)

    def tbl(data,cw,style_extra=[]):
        t=Table(data,colWidths=cw)
        base=[
            ('FONTNAME',(0,0),(-1,-1),'Courier'),('FONTSIZE',(0,0),(-1,-1),8.5),
            ('BACKGROUND',(0,0),(-1,0),colors.Color(0,0.25,0.25)),
            ('TEXTCOLOR',(0,0),(-1,0),colors.white),
            ('FONTNAME',(0,0),(-1,0),'Courier-Bold'),
            ('BACKGROUND',(0,1),(-1,-1),DGRAY),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[DGRAY,MGRAY]),
            ('TEXTCOLOR',(0,1),(0,-1),CYAN),
            ('TEXTCOLOR',(1,1),(-1,-1),colors.white),
            ('GRID',(0,0),(-1,-1),0.3,LGRAY),
            ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
            ('LEFTPADDING',(0,0),(-1,-1),8),
        ]
        t.setStyle(TableStyle(base+style_extra))
        return t

    # ── Save plots ───────────────────────────────────────────────
    def save_fig(build_fn, figsize=(14,5)):
        fig,ax=plt.subplots(figsize=figsize,facecolor='#080808')
        if isinstance(ax,np.ndarray):
            for a in ax.flat:
                a.set_facecolor('#0a0a0a'); a.tick_params(colors='#777',labelsize=7)
                a.grid(True,color='#1e1e1e',lw=0.6,ls='--')
                for sp in a.spines.values(): sp.set_edgecolor('#333')
        else:
            ax.set_facecolor('#0a0a0a'); ax.tick_params(colors='#777',labelsize=7)
            ax.grid(True,color='#1e1e1e',lw=0.6,ls='--')
            for sp in ax.spines.values(): sp.set_edgecolor('#333')
        build_fn(fig,ax)
        buf=BytesIO()
        fig.savefig(buf,format='png',dpi=130,bbox_inches='tight',facecolor='#080808')
        buf.seek(0); plt.close(fig); return buf
    print('.',end='',flush=True)

    ptc=[TC[int(v)] for v in thr]

    def polar_fn(fig,ax):
        θ=np.linspace(0,np.pi,300)
        for r in [50,100,150,200,300,MAX_R]:
            ax.plot(r*np.cos(θ),r*np.sin(θ),':',color='#252525',lw=0.7)
            ax.text(2,r+3,str(r),color='#444',fontsize=5.5,fontfamily='monospace')
        for a in range(0,181,30):
            ar=np.deg2rad(a); ax.plot([0,MAX_R*np.cos(ar)],[0,MAX_R*np.sin(ar)],':',color='#1c1c1c',lw=0.5)
        ax.scatter(dst*np.cos(np.deg2rad(ang)),dst*np.sin(np.deg2rad(ang)),c=ptc,s=8,alpha=0.7,zorder=3)
        ax.set_xlim(-MAX_R,MAX_R); ax.set_ylim(-5,MAX_R+25)
        ax.set_title('POLAR RADAR VIEW',color='#00DDDD',fontweight='bold',fontsize=10)
        ax.set_xlabel('X (cm)',color='#888',fontsize=8); ax.set_ylabel('Y (cm)',color='#888',fontsize=8)

    def cart_fn(fig,ax):
        ax.axhline(0,color='#2a2a2a',lw=0.8); ax.axvline(0,color='#2a2a2a',lw=0.8)
        ax.scatter(xc,yc,c=ptc,s=8,alpha=0.7)
        ax.set_xlim(-MAX_R,MAX_R); ax.set_ylim(0,MAX_R)
        ax.set_title('CARTESIAN TARGET MAP',color='#00DDDD',fontweight='bold',fontsize=10)
        ax.set_xlabel('X = r·cos(θ) [cm]',color='#888',fontsize=8)
        ax.set_ylabel('Y = r·sin(θ) [cm]',color='#888',fontsize=8)

    def dist_fn(fig,ax):
        ax.fill_between(t,0,50,color='red',alpha=0.07)
        ax.fill_between(t,50,100,color='orange',alpha=0.07)
        ax.fill_between(t,100,150,color='yellow',alpha=0.06)
        ax.axhline(150,ls='--',color='#00aa00',lw=0.8)
        ax.axhline(100,ls='--',color='#cccc00',lw=0.8)
        ax.axhline(50, ls='--',color='#ff5500',lw=0.8)
        ax.plot(t,dst,'-',color='#334455',lw=0.8,alpha=0.6,label='Raw')
        ax.plot(t,dsf,'-',color='#00ccdd',lw=1.5,label='Filtered (Kalman+MA)')
        ax.set_ylim(0,MAX_R); ax.set_title('DISTANCE vs TIME',color='#00DDDD',fontweight='bold',fontsize=10)
        ax.set_xlabel('Time (s)',color='#888',fontsize=8); ax.set_ylabel('Distance (cm)',color='#888',fontsize=8)
        ax.legend(fontsize=7,facecolor='#111',labelcolor='#aaa')

    def ang_thr_fn(fig,axes):
        ax1,ax2=axes
        ax1.plot(t,ang,'-',color='#aa55ff',lw=1.3)
        ax1.set_ylim(-5,185); ax1.set_yticks(range(0,181,30))
        ax1.set_title('ANGLE vs TIME',color='#00DDDD',fontweight='bold',fontsize=10)
        ax1.set_xlabel('Time (s)',color='#888',fontsize=8); ax1.set_ylabel('Angle (°)',color='#888',fontsize=8)
        ax2.step(t,thr,where='post',color='#ccc',lw=1.1)
        ax2.scatter(t,thr,c=ptc,s=10,alpha=0.7,zorder=3)
        ax2.set_ylim(-0.5,3.5); ax2.set_yticks([0,1,2,3])
        ax2.set_yticklabels(['SAFE','WARNING','DANGER','CRITICAL'],color='#aaa',fontsize=7)
        ax2.set_title('THREAT LEVEL vs TIME',color='#00DDDD',fontweight='bold',fontsize=10)
        ax2.set_xlabel('Time (s)',color='#888',fontsize=8)

    img_polar = save_fig(polar_fn,(7,5.5))
    img_cart  = save_fig(cart_fn,(7,5.5))
    img_dist  = save_fig(dist_fn,(14,4.5))
    img_angthr= save_fig(ang_thr_fn,(14,4.5)) if False else None

    # Two-panel (angle + threat)
    def at_fn(fig,axes): ang_thr_fn(fig,axes)
    fig2,ax2s=plt.subplots(1,2,figsize=(14,4.5),facecolor='#080808')
    for a in ax2s:
        a.set_facecolor('#0a0a0a'); a.tick_params(colors='#777',labelsize=7)
        a.grid(True,color='#1e1e1e',lw=0.6,ls='--')
        for sp in a.spines.values(): sp.set_edgecolor('#333')
    ax2s[0].plot(t,ang,'-',color='#aa55ff',lw=1.3)
    ax2s[0].set_ylim(-5,185); ax2s[0].set_yticks(range(0,181,30))
    ax2s[0].set_title('ANGLE vs TIME',color='#00DDDD',fontweight='bold',fontsize=10)
    ax2s[0].set_xlabel('Time (s)',color='#888',fontsize=8); ax2s[0].set_ylabel('Angle (°)',color='#888',fontsize=8)
    ax2s[1].step(t,thr,where='post',color='#ccc',lw=1.1)
    ax2s[1].scatter(t,thr,c=ptc,s=10,alpha=0.7,zorder=3)
    ax2s[1].set_ylim(-0.5,3.5); ax2s[1].set_yticks([0,1,2,3])
    ax2s[1].set_yticklabels(['SAFE','WARNING','DANGER','CRITICAL'],color='#aaa',fontsize=7)
    ax2s[1].set_title('THREAT LEVEL vs TIME',color='#00DDDD',fontweight='bold',fontsize=10)
    ax2s[1].set_xlabel('Time (s)',color='#888',fontsize=8)
    buf_at=BytesIO()
    fig2.savefig(buf_at,format='png',dpi=130,bbox_inches='tight',facecolor='#080808')
    buf_at.seek(0); plt.close(fig2)
    print('.',end='',flush=True)

    # ── Build PDF ─────────────────────────────────────────────────
    doc=SimpleDocTemplate(fname,pagesize=A4,
        leftMargin=1.4*cm,rightMargin=1.4*cm,topMargin=1.4*cm,bottomMargin=1.4*cm)
    story=[]
    hr=lambda: HRFlowable(width='100%',thickness=0.6,color=CYAN,spaceAfter=8)

    # ── PAGE 1: Cover ────────────────────────────────────────────
    story.append(Spacer(1,0.8*cm))
    story.append(Paragraph('INTELLIGENT RADAR ENGINEERING SYSTEM',S('t1',20,CYAN,True,TA_CENTER,4)))
    story.append(Paragraph('v3.0  —  Professional Analysis Report',S('t2',13,colors.Color(0.7,0.7,0.7),False,TA_CENTER,6)))
    story.append(hr())
    meta=[
        ['Field','Value'],
        ['Report Date',now.strftime('%Y-%m-%d  %H:%M:%S')],
        ['Connection Mode',session_mode.upper()],
        ['Session Duration',f'{dur:.1f} s  ({dur/60:.1f} min)'],
        ['Total Samples',f'{len(dst):,}'],
        ['Sample Rate',f'{len(dst)/max(dur,1):.1f} samples/s'],
        ['Distance Range',f'{dmin:.1f}  —  {dmax:.1f} cm'],
        ['Dominant Threat',dom_t],
        ['Max Threat Score',f'{max_sc:.1f} / 100'],
        ['Filter Applied','Kalman + Moving Average (window=7)'],
    ]
    story.append(tbl(meta,[4.5*cm,W-4.5*cm]))
    story.append(Spacer(1,0.4*cm))
    story.append(Paragraph('ENGINEERING STATISTICS',S('s1',11,CYAN,True,TA_LEFT,5)))
    story.append(hr())
    stats=[
        ['Parameter','Raw Value','Filtered Value','Unit'],
        ['Min Distance',f'{float(np.min(dst)):.3f}',f'{dmin:.3f}','cm'],
        ['Max Distance',f'{float(np.max(dst)):.3f}',f'{dmax:.3f}','cm'],
        ['Mean Distance',f'{float(np.mean(dst)):.3f}',f'{dmean:.3f}','cm'],
        ['Std Deviation σ',f'{float(np.std(dst)):.3f}',f'{dstd:.3f}','cm'],
        ['Max Threat Score','—',f'{max_sc:.2f}','/ 100'],
        ['Approaching Time','—',f'{app_p:.1f}','%'],
        ['Leaving Time','—',f'{lv_p:.1f}','%'],
        ['Stable Time','—',f'{st_p:.1f}','%'],
    ]
    story.append(tbl(stats,[5*cm,3.5*cm,3.5*cm,W-12*cm]))
    story.append(Spacer(1,0.4*cm))
    story.append(Paragraph('THREAT DISTRIBUTION',S('td',11,CYAN,True,TA_LEFT,5)))
    story.append(hr())
    thr_tbl=[['Level','Count','Percentage','Visual']]
    for i,(lb,co) in enumerate(zip(TL.values(),TCOLORS)):
        bar='▓'*max(1,int(thr_p[i]/5))
        thr_tbl.append([lb,str(thr_c[i]),f'{thr_p[i]:.1f}%',bar])
    tt=tbl(thr_tbl,[3.5*cm,3*cm,3.5*cm,W-10*cm])
    tt.setStyle(TableStyle([
        ('FONTNAME',(0,0),(-1,-1),'Courier'),('FONTSIZE',(0,0),(-1,-1),8.5),
        ('BACKGROUND',(0,0),(-1,0),colors.Color(0,0.25,0.25)),
        ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Courier-Bold'),
        ('BACKGROUND',(0,1),(-1,-1),DGRAY),('ROWBACKGROUNDS',(0,1),(-1,-1),[DGRAY,MGRAY]),
        ('TEXTCOLOR',(0,1),(0,1),CGREEN),('TEXTCOLOR',(0,2),(0,2),CYELL),
        ('TEXTCOLOR',(0,3),(0,3),CORANG),('TEXTCOLOR',(0,4),(0,4),CRED),
        ('TEXTCOLOR',(1,1),(-1,-1),colors.white),
        ('GRID',(0,0),(-1,-1),0.3,LGRAY),
        ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LEFTPADDING',(0,0),(-1,-1),8),
    ]))
    story.append(tt)
    story.append(PageBreak())

    # ── PAGE 2: Plots ────────────────────────────────────────────
    story.append(Paragraph('RADAR VISUALIZATION PLOTS',S('p1',13,CYAN,True,TA_CENTER,6)))
    story.append(hr())
    half=(W-0.4*cm)/2
    row1=Table([[Image(img_polar,width=half,height=half*0.78),
                 Image(img_cart, width=half,height=half*0.78)]],
               colWidths=[half,half])
    row1.setStyle(TableStyle([('ALIGN',(0,0),(-1,-1),'CENTER'),
                               ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
                               ('LEFTPADDING',(0,0),(-1,-1),2),('RIGHTPADDING',(0,0),(-1,-1),2)]))
    story.append(row1)
    story.append(Spacer(1,0.3*cm))
    story.append(Image(img_dist,width=W,height=W*0.32))
    story.append(Spacer(1,0.3*cm))
    story.append(Image(buf_at,width=W,height=W*0.32))
    story.append(PageBreak())
    print('.',end='',flush=True)

    # ── PAGE 3: Math Analysis ────────────────────────────────────
    story.append(Paragraph('TRIGONOMETRIC MATHEMATICAL ANALYSIS',S('m1',13,CYAN,True,TA_CENTER,6)))
    story.append(hr())
    story.append(Paragraph('Applied Formulas',S('m2',10,CYAN,True,TA_LEFT,4)))
    fml=[
        ['Formula','Expression','Description'],
        ['sin(θ)','opposite / hypotenuse = y / r','Sine of radar scan angle'],
        ['cos(θ)','adjacent / hypotenuse = x / r','Cosine of radar scan angle'],
        ['tan(θ)','sin(θ) / cos(θ) = y / x','Tangent of radar scan angle'],
        ['x','r · cos(θ)','Cartesian horizontal coordinate'],
        ['y','r · sin(θ)','Cartesian vertical coordinate'],
        ['r (verify)','sqrt(x² + y²)','Pythagorean distance verification'],
        ['θ (verify)','atan2(y, x)','Angle recovery from Cartesian'],
        ['dD/dt','(D₂ - D₁) / (t₂ - t₁)','Rate of change (approach velocity)'],
        ['Score','100 - (r/r_max)×100 + velocity_bonus','Threat score 0–100'],
    ]
    story.append(tbl(fml,[2.8*cm,5.5*cm,W-8.3*cm]))
    story.append(Spacer(1,0.35*cm))
    story.append(Paragraph('Step-by-Step Solved Examples',S('m3',10,CYAN,True,TA_LEFT,4)))
    story.append(hr())

    idx_list=np.linspace(0,len(dst)-1,min(5,len(dst)),dtype=int)
    for si,idx in enumerate(idx_list):
        r_v=float(dsf[idx]); a_v=float(ang[idx])
        m=trig_math(r_v,a_v)
        tv_s=f'{m["tan"]:.6f}' if not np.isinf(m['tan']) else 'undefined'
        ok_r='PASS ✓' if abs(m['r_v']-r_v)<0.15 else 'FAIL ✗'
        ok_a='PASS ✓' if abs(m['a_v']-a_v)<0.6 else 'FAIL ✗'
        sol=[
            [f'Example {si+1}  —  t = {float(t[idx]):.2f}s  |  Sample #{idx+1}','',''],
            ['GIVEN','r (distance)',f'{r_v:.4f} cm'],
            ['GIVEN','θ (angle)',f'{a_v:.4f} °'],
            ['Step 1','sin(θ)',f'sin({a_v:.2f}°) = {m["sin"]:.6f}'],
            ['Step 2','cos(θ)',f'cos({a_v:.2f}°) = {m["cos"]:.6f}'],
            ['Step 3','tan(θ)',f'tan({a_v:.2f}°) = {tv_s}'],
            ['Step 4','x = r·cos(θ)',f'{r_v:.4f} × {m["cos"]:.6f} = {m["x"]:.4f} cm'],
            ['Step 5','y = r·sin(θ)',f'{r_v:.4f} × {m["sin"]:.6f} = {m["y"]:.4f} cm'],
            ['Verify','r = sqrt(x²+y²)',f'sqrt({m["x"]:.3f}²+{m["y"]:.3f}²) = {m["r_v"]:.4f} cm  [{ok_r}]'],
            ['Verify','θ = atan2(y,x)',f'atan2({m["y"]:.3f},{m["x"]:.3f}) = {m["a_v"]:.4f}°  [{ok_a}]'],
        ]
        st=Table(sol,colWidths=[2.2*cm,5.2*cm,W-7.4*cm])
        vok=colors.Color(0,0.75,0)
        st.setStyle(TableStyle([
            ('FONTNAME',(0,0),(-1,-1),'Courier'),('FONTSIZE',(0,0),(-1,-1),8),
            ('SPAN',(0,0),(-1,0)),
            ('BACKGROUND',(0,0),(-1,0),colors.Color(0,0.18,0.18)),
            ('TEXTCOLOR',(0,0),(-1,0),CYAN),('FONTNAME',(0,0),(-1,0),'Courier-Bold'),
            ('BACKGROUND',(0,1),(-1,-1),DGRAY),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[DGRAY,MGRAY]),
            ('TEXTCOLOR',(0,1),(0,-1),colors.Color(0.5,0.5,0.5)),
            ('TEXTCOLOR',(1,1),(1,-1),CYAN),
            ('TEXTCOLOR',(2,1),(2,-1),colors.white),
            ('TEXTCOLOR',(2,8),(2,9),vok),
            ('GRID',(0,0),(-1,-1),0.3,colors.Color(0.22,0.22,0.22)),
            ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('LEFTPADDING',(0,0),(-1,-1),8),
        ]))
        story.append(st); story.append(Spacer(1,0.2*cm))
    story.append(PageBreak())
    print('.',end='',flush=True)

    # ── PAGE 4: Trig Table ───────────────────────────────────────
    story.append(Paragraph('TRIGONOMETRIC VALUES TABLE',S('t4',13,CYAN,True,TA_CENTER,6)))
    story.append(hr())
    step=max(1,len(dst)//70)
    trig_rows=[['t(s)','θ°','r(cm)','r_f(cm)','sin(θ)','cos(θ)','tan(θ)','x(cm)','y(cm)','Verify','Threat']]
    for i in range(0,len(dst),step):
        r_v=float(dsf[i]); a_v=float(ang[i])
        m=trig_math(r_v,a_v)
        tv_s=f'{m["tan"]:.4f}' if not np.isinf(m["tan"]) else 'inf'
        ok='OK' if abs(m['r_v']-r_v)<0.15 else '!'
        trig_rows.append([
            f'{t[i]:.2f}',f'{a_v:.1f}',f'{float(dst[i]):.2f}',f'{r_v:.2f}',
            f'{m["sin"]:.5f}',f'{m["cos"]:.5f}',tv_s,
            f'{m["x"]:.2f}',f'{m["y"]:.2f}',ok,TL[int(thr[i])],
        ])
    cw=[1.6,1.4,1.8,1.8,2,2,2,2,2,1.3,W/cm-20.9]
    cw=[c*cm for c in cw]
    tr_t=Table(trig_rows,colWidths=cw,repeatRows=1)
    ts_=[
        ('FONTNAME',(0,0),(-1,-1),'Courier'),('FONTSIZE',(0,0),(-1,-1),6.2),
        ('BACKGROUND',(0,0),(-1,0),colors.Color(0,0.25,0.25)),
        ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Courier-Bold'),
        ('BACKGROUND',(0,1),(-1,-1),DGRAY),('ROWBACKGROUNDS',(0,1),(-1,-1),[DGRAY,MGRAY]),
        ('TEXTCOLOR',(0,1),(-1,-1),colors.white),
        ('GRID',(0,0),(-1,-1),0.3,LGRAY),
        ('ALIGN',(0,0),(-1,-1),'CENTER'),
        ('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2),
    ]
    thrmap={'SAFE':CGREEN,'WARNING':CYELL,'DANGER':CORANG,'CRITICAL':CRED}
    for ri,row in enumerate(trig_rows[1:],1):
        ts_.append(('TEXTCOLOR',(10,ri),(10,ri),thrmap.get(row[10],colors.white)))
        if row[9]!='OK': ts_.append(('TEXTCOLOR',(9,ri),(9,ri),CRED))
        else: ts_.append(('TEXTCOLOR',(9,ri),(9,ri),CGREEN))
    tr_t.setStyle(TableStyle(ts_))
    story.append(tr_t)
    story.append(PageBreak())
    print('.',end='',flush=True)

    # ── PAGE 5: Full Data Log ────────────────────────────────────
    story.append(Paragraph('FULL SESSION DATA LOG',S('d1',13,CYAN,True,TA_CENTER,6)))
    story.append(hr())
    step2=max(1,len(dst)//80)
    dlog=[['#','t(s)','θ°','Raw cm','Flt cm','X cm','Y cm','dD/dt','Score','Threat']]
    for i in range(0,len(dst),step2):
        dlog.append([
            str(i+1),f'{t[i]:.2f}',f'{ang[i]:.1f}',
            f'{float(dst[i]):.2f}',f'{float(dsf[i]):.2f}',
            f'{float(xc[i]):.2f}',f'{float(yc[i]):.2f}',
            f'{float(rt[i]):+.1f}',f'{scores[i]:.1f}',
            TL[int(thr[i])],
        ])
    cw3=[1.2,1.6,1.4,1.8,1.8,2,2,1.8,1.8,W/cm-15.4]
    cw3=[c*cm for c in cw3]
    dl_t=Table(dlog,colWidths=cw3,repeatRows=1)
    ts3=[
        ('FONTNAME',(0,0),(-1,-1),'Courier'),('FONTSIZE',(0,0),(-1,-1),6.5),
        ('BACKGROUND',(0,0),(-1,0),colors.Color(0,0.25,0.25)),
        ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Courier-Bold'),
        ('BACKGROUND',(0,1),(-1,-1),DGRAY),('ROWBACKGROUNDS',(0,1),(-1,-1),[DGRAY,MGRAY]),
        ('TEXTCOLOR',(0,1),(-1,-1),colors.white),
        ('GRID',(0,0),(-1,-1),0.3,LGRAY),('ALIGN',(0,0),(-1,-1),'CENTER'),
        ('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2),
    ]
    for ri,row in enumerate(dlog[1:],1):
        ts3.append(('TEXTCOLOR',(9,ri),(9,ri),thrmap.get(row[9],colors.white)))
    dl_t.setStyle(TableStyle(ts3))
    story.append(dl_t)

    # Footer
    story.append(Spacer(1,0.5*cm))
    story.append(HRFlowable(width='100%',thickness=0.4,color=CYAN,spaceAfter=3))
    story.append(Paragraph(
        f'Intelligent Radar Engineering System v3.0  |  {now.strftime("%Y-%m-%d %H:%M:%S")}  |  Samples: {len(dst):,}',
        S('f1',6.5,colors.Color(0.45,0.45,0.45),False,TA_CENTER,0)))

    doc.build(story)
    print(f' Done\n\n  Report saved:\n  {fname}\n')
    os.startfile(fname)

# ================================================================
#  SCAN
# ================================================================
def scan(port):
    global B, ALL, kalman
    B={k:[] for k in B}; ALL={k:[] for k in ALL}
    kalman=Kalman()

    print(f'  Connecting to {port}',end='',flush=True)
    try:
        ser=serial.Serial(port,BAUD,timeout=1)
        time.sleep(2); ser.flushInput()
    except Exception as e:
        print(f'\n  [ERROR] {e}\n'); return

    for _ in range(4): time.sleep(0.2); print('.',end='',flush=True)
    print('  CONNECTED\n')
    print(f"  {'θ':5}  {'Raw':8}  {'Flt':8}  {'t':9}  {'x':8}  {'y':8}  {'Rate':8}  Threat")
    print(f"  {'-'*70}")

    fig,axes=make_fig()
    plt.ion(); plt.show()
    s=0
    try:
        while plt.fignum_exists(fig.number):
            if ser.in_waiting==0: plt.pause(0.01); continue
            try: line=ser.readline().decode('utf-8',errors='ignore').strip()
            except: continue
            parts=line.split(',')
            if len(parts)!=3: continue
            try: ang=float(parts[0]); dst=float(parts[1]); tms=float(parts[2])
            except: continue

            dst=min(dst,MAX_R)
            ts=tms/1000.0
            dst_k=kalman.update(dst)
            dst_f=moving_avg(B['dst_f']+[dst_k]) if B['dst_f'] else dst_k
            xc=dst_f*np.cos(np.deg2rad(ang)); yc=dst_f*np.sin(np.deg2rad(ang))
            rate=((dst_f-B['dst_f'][-1])/max(ts-B['t'][-1],1e-6)) if B['t'] else 0.0
            thr=classify(dst_f,rate)

            for k,v in zip(['ang','dst','dst_f','t','x','y','thr','rate'],
                           [ang,dst,dst_f,ts,xc,yc,thr,rate]):
                B[k].append(v); ALL[k].append(v)
                if len(B[k])>BUF: B[k].pop(0)

            s+=1
            if s%5==0:
                print(f'  {ang:5.1f}  {dst:8.2f}  {dst_f:8.2f}  {ts:9.3f}'
                      f'  {xc:8.2f}  {yc:8.2f}  {rate:+8.2f}  {TL[thr]}')
            if s%PLOT_EVERY==0: draw(axes)

    except KeyboardInterrupt: print('\n  Stopped.')
    finally:
        ser.close()
        print(f'\n  Session ended  |  Samples: {s:,}\n')
        if s>10:
            if input('  Generate PDF report? [Y/n] > ').strip().lower()!='n':
                generate_report()

# ================================================================
#  MAIN
# ================================================================
boot()
c=choose_connection()
session_mode='usb' if c=='1' else 'bluetooth'

if c=='3':
    bt_guide()
    c=choose_connection()
    session_mode='usb' if c=='1' else 'bluetooth'

if c=='1':
    print('\n  ────────────────────────────────────────────')
    print('  Step 1/4  Searching for Arduino...')
    port=find_usb()
    if not port:
        port=input('  Enter COM port (e.g. COM3): ').strip()
        if not port: input('  Press Enter to exit...'); sys.exit()
    else: print(f'  [OK] Found on {port}')

    print('\n  Step 2/4  Checking arduino-cli...')
    if not dl_cli(): input('Press Enter...'); sys.exit()
    print('  [OK] arduino-cli ready')

    print('\n  Step 3/4  Setting up Arduino environment...')
    if not setup_cli(): input('Press Enter...'); sys.exit()
    print('  [OK] Environment ready')

    print('\n  Step 4/4  Compiling & uploading...')
    if not upload(port): input('Press Enter...'); sys.exit()
    print('  ────────────────────────────────────────────\n')
    scan(port)

else:
    print('\n  BLUETOOTH MODE')
    print('  Make sure Arduino has the sketch uploaded (run USB mode first).\n')
    port=find_bt()
    if not port: port=input('  Enter BT COM port: ').strip()
    if not port: input('Press Enter...'); sys.exit()
    scan(port)

input('  Press Enter to exit...')
