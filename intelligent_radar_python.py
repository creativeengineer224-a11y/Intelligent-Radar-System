"""
================================================================
 INTELLIGENT RADAR SYSTEM — Python Version
 Libraries: pyserial, matplotlib, numpy
 Install:   pip install pyserial matplotlib numpy
================================================================
"""

import serial
import serial.tools.list_ports
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.animation import FuncAnimation
import time
import sys
import os

# ── CONFIG ───────────────────────────────────────────────────────
BAUD_RATE   = 9600
MAX_RANGE   = 400       # cm
BUFFER_SIZE = 500       # rolling window

# ── GLOBAL DATA BUFFERS ──────────────────────────────────────────
angles     = []
distances  = []
timestamps = []
x_coords   = []
y_coords   = []
threats    = []
rates      = []

ser = None

THREAT_COLORS = {
    0: '#00E600',   # SAFE    — green
    1: '#E6E600',   # WARNING — yellow
    2: '#FF8000',   # DANGER  — orange
    3: '#FF0000',   # CRITICAL— red
}
THREAT_LABELS = {0: 'SAFE', 1: 'WARNING', 2: 'DANGER', 3: 'CRITICAL'}

# ================================================================
#  BOOT SCREEN
# ================================================================
def boot_screen():
    os.system('cls' if os.name == 'nt' else 'clear')
    print("""
  ██████╗  █████╗ ██████╗  █████╗ ██████╗
  ██╔══██╗██╔══██╗██╔══██╗██╔══██╗██╔══██╗
  ██████╔╝███████║██║  ██║███████║██████╔╝
  ██╔══██╗██╔══██║██║  ██║██╔══██║██╔══██╗
  ██║  ██║██║  ██║██████╔╝██║  ██║██║  ██║
  ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝

  ┌──────────────────────────────────────────────┐
  │   INTELLIGENT RADAR SYSTEM  v1.0  [Python]   │
  │   Arduino + Python | Real-Time Analysis       │
  │   HC-SR04 | Servo | LCD | Buzzer              │
  └──────────────────────────────────────────────┘""")
    print("\n  Initializing", end='', flush=True)
    for _ in range(5):
        time.sleep(0.3)
        print('.', end='', flush=True)
    print("  READY\n")

# ================================================================
#  MAIN MENU
# ================================================================
def show_menu():
    print("""
  ╔══════════════════════════════════════════╗
  ║            MAIN MENU                    ║
  ╠══════════════════════════════════════════╣
  ║  [1]  Start Radar Scan                  ║
  ║  [2]  List Available COM Ports           ║
  ║  [3]  Wiring Guide                      ║
  ║  [4]  Math Formulas Reference            ║
  ║  [5]  About System                      ║
  ║  [0]  Exit                              ║
  ╚══════════════════════════════════════════╝""")

# ================================================================
#  LIST COM PORTS
# ================================================================
def list_ports():
    print("\n  ┌─────────────────────────────┐")
    print("  │   Available Serial Ports     │")
    print("  └─────────────────────────────┘")
    ports = serial.tools.list_ports.comports()
    if not ports:
        print("  [!] No COM ports found.")
        print("  [?] Make sure Arduino is connected via USB.\n")
    else:
        for i, p in enumerate(ports):
            print(f"  [{i+1}] {p.device}  —  {p.description}")
    print()

# ================================================================
#  WIRING GUIDE
# ================================================================
def show_wiring():
    print("""
  ╔══════════════════════════════════════════════╗
  ║            WIRING GUIDE                     ║
  ╚══════════════════════════════════════════════╝

  HC-SR04 Ultrasonic:
    VCC  →  5V       GND  →  GND
    TRIG →  Pin 9    ECHO →  Pin 10

  Servo Motor SG90:
    RED    →  5V     BROWN  →  GND
    ORANGE →  Pin 6  (PWM)

  LCD 16x2 (I2C):
    VCC → 5V   GND → GND   SDA → A4   SCL → A5

  Buzzer:
    (+) →  Pin 8     (−) →  GND
""")
    input("  Press Enter to return...")

# ================================================================
#  MATH REFERENCE
# ================================================================
def show_math():
    print("""
  ╔══════════════════════════════════════════════╗
  ║         MATHEMATICAL MODELS                 ║
  ╚══════════════════════════════════════════════╝

  Polar → Cartesian:
    x = r * cos(theta)
    y = r * sin(theta)
    tan(theta) = y / x  →  theta = atan2(y, x)

  Rate of Change:
    dD/dt = (D2 - D1) / (t2 - t1)   [cm/s]
    Negative → Approaching
    Positive → Leaving

  Threat Score (0-100):
    prox_score = 100 - (D / D_max) * 100
    vel_bonus  = clamp(-rate * 1.5, 0, 30)
    score = clamp(prox_score + vel_bonus, 0, 100)

  Threat Levels:
    D > 150 cm  →  SAFE
    D > 100 cm  →  WARNING
    D >  50 cm  →  DANGER
    D <=  50 cm →  CRITICAL
    + If approaching > 20 cm/s → escalate +1
""")
    input("  Press Enter to return...")

# ================================================================
#  ABOUT
# ================================================================
def show_about():
    print("""
  ╔══════════════════════════════════════════════╗
  ║              ABOUT SYSTEM                   ║
  ╚══════════════════════════════════════════════╝

  Platform   : Arduino UNO/NANO + Python 3
  Sensor     : HC-SR04 (2 cm - 400 cm)
  Sweep      : 0 to 180 degrees, step 2 deg
  Baud Rate  : 9600
  Visualize  : 5 real-time engineering plots
  Analysis   : Polar/Cartesian, threat, rate

  Serial Format from Arduino:
    angle,distance_cm,timestamp_ms
    Example:  45,87.43,12345
""")
    input("  Press Enter to return...")

# ================================================================
#  MATH FUNCTIONS
# ================================================================
def classify_threat(dist, rate):
    if   dist > 150: base = 0
    elif dist > 100: base = 1
    elif dist >  50: base = 2
    else:            base = 3
    if rate < -20 and base < 3:
        base += 1
    return base

def compute_threat_score(dist, rate):
    prox = max(0, 100 - (dist / MAX_RANGE) * 100)
    vel  = max(0, min(30, -rate * 1.5))
    return min(100, prox + vel)

# ================================================================
#  DASHBOARD SETUP
# ================================================================
def create_dashboard():
    fig = plt.figure(figsize=(19, 10), facecolor='black')
    fig.canvas.manager.set_window_title('Intelligent Radar System — Engineering Dashboard')

    fig.text(0.5, 0.975,
        '◈  INTELLIGENT RADAR SYSTEM  |  Real-Time Engineering Analysis  ◈',
        ha='center', va='top', color='cyan',
        fontsize=11, fontweight='bold', fontfamily='monospace')

    gs = gridspec.GridSpec(2, 3, figure=fig,
                           left=0.05, right=0.97,
                           top=0.94, bottom=0.06,
                           wspace=0.35, hspace=0.38)

    axes = [fig.add_subplot(gs[i // 3, i % 3]) for i in range(6)]

    for ax in axes:
        ax.set_facecolor('black')
        ax.tick_params(colors='white', labelsize=7)
        ax.xaxis.label.set_color('white')
        ax.yaxis.label.set_color('white')
        ax.title.set_color('cyan')
        for spine in ax.spines.values():
            spine.set_edgecolor('#444444')
        ax.grid(True, color='#2a2a2a', linewidth=0.6)

    return fig, axes

# ================================================================
#  PLOT UPDATE
# ================================================================
def update_plots(axes, sample_count):
    if len(distances) < 2:
        return

    n   = min(len(angles), BUFFER_SIZE)
    ang = np.array(angles[-n:])
    dst = np.array(distances[-n:])
    t   = np.array(timestamps[-n:])
    xc  = np.array(x_coords[-n:])
    yc  = np.array(y_coords[-n:])
    thr = np.array(threats[-n:], dtype=int)

    cur_thr  = thr[-1]
    cur_col  = THREAT_COLORS[cur_thr]
    cur_rate = rates[-1] if rates else 0

    ax1, ax2, ax3, ax4, ax5, ax6 = axes

    # ── Plot 1: Polar Radar ──────────────────────────────────────
    ax1.cla()
    ax1.set_facecolor('black')
    ax1.grid(True, color='#2a2a2a')
    theta_ring = np.linspace(0, np.pi, 300)
    for r in [50, 100, 150, 200, 300, MAX_RANGE]:
        ax1.plot(r*np.cos(theta_ring), r*np.sin(theta_ring),
                 ':', color='#303030', linewidth=0.6)
        ax1.text(-r+2, 5, f'{r}', color='#505050', fontsize=6, fontfamily='monospace')
    for a in range(0, 181, 30):
        ar = np.deg2rad(a)
        ax1.plot([0, MAX_RANGE*np.cos(ar)], [0, MAX_RANGE*np.sin(ar)],
                 ':', color='#252525', linewidth=0.5)
    cols = [THREAT_COLORS[int(th)] for th in thr]
    ax1.scatter(dst*np.cos(np.deg2rad(ang)),
                dst*np.sin(np.deg2rad(ang)),
                c=cols, s=15, zorder=3)
    xb = dst[-1]*np.cos(np.deg2rad(ang[-1]))
    yb = dst[-1]*np.sin(np.deg2rad(ang[-1]))
    ax1.plot([0, xb], [0, yb], '-', color='#00cc00', linewidth=2)
    ax1.scatter([xb], [yb], c=cur_col, s=70, zorder=5, edgecolors='white', linewidths=0.8)
    ax1.scatter([0], [0], c='white', s=50, zorder=6)
    ax1.set_xlim(-MAX_RANGE, MAX_RANGE)
    ax1.set_ylim(0, MAX_RANGE)
    ax1.set_title('POLAR RADAR VIEW', color='cyan', fontweight='bold', fontsize=9)
    ax1.set_xlabel('X (cm)', color='white'); ax1.set_ylabel('Y (cm)', color='white')
    ax1.tick_params(colors='white', labelsize=7)

    # ── Plot 2: Cartesian ────────────────────────────────────────
    ax2.cla()
    ax2.set_facecolor('black')
    ax2.grid(True, color='#2a2a2a')
    ax2.axhline(0, color='#333333', linewidth=0.7)
    ax2.axvline(0, color='#333333', linewidth=0.7)
    ax2.scatter(xc, yc, c=cols, s=15)
    ax2.scatter([xc[-1]], [yc[-1]], c=cur_col, s=75, edgecolors='white', linewidths=1.2)
    ax2.set_xlim(-MAX_RANGE, MAX_RANGE)
    ax2.set_ylim(0, MAX_RANGE)
    ax2.set_title('CARTESIAN TARGET MAP', color='cyan', fontweight='bold', fontsize=9)
    ax2.set_xlabel('X = r·cos(θ)  [cm]', color='white')
    ax2.set_ylabel('Y = r·sin(θ)  [cm]', color='white')
    ax2.tick_params(colors='white', labelsize=7)

    # ── Plot 3: Distance vs Time ─────────────────────────────────
    ax3.cla()
    ax3.set_facecolor('black')
    ax3.grid(True, color='#2a2a2a')
    if len(t) >= 2:
        ax3.fill_between(t, 0,  50, color='red',           alpha=0.07)
        ax3.fill_between(t, 50, 100, color='orange',        alpha=0.07)
        ax3.fill_between(t, 100, 150, color='yellow',       alpha=0.07)
    ax3.axhline(150, linestyle='--', color='green',  linewidth=0.8, label='SAFE')
    ax3.axhline(100, linestyle='--', color='yellow', linewidth=0.8, label='WARNING')
    ax3.axhline(50,  linestyle='--', color='red',    linewidth=0.8, label='DANGER')
    ax3.plot(t, dst, '-', color='cyan', linewidth=1.4)
    ax3.scatter([t[-1]], [dst[-1]], c=cur_col, s=60, zorder=5)
    ax3.set_ylim(0, MAX_RANGE)
    ax3.set_title('DISTANCE vs TIME', color='cyan', fontweight='bold', fontsize=9)
    ax3.set_xlabel('Time (s)', color='white'); ax3.set_ylabel('Distance (cm)', color='white')
    ax3.tick_params(colors='white', labelsize=7)

    # ── Plot 4: Angle vs Time ────────────────────────────────────
    ax4.cla()
    ax4.set_facecolor('black')
    ax4.grid(True, color='#2a2a2a')
    ax4.plot(t, ang, '-', color='#BB66FF', linewidth=1.4)
    ax4.scatter([t[-1]], [ang[-1]], c='white', s=60, zorder=5)
    ax4.set_ylim(-5, 185)
    ax4.set_yticks(range(0, 181, 30))
    ax4.set_title('ANGLE vs TIME', color='cyan', fontweight='bold', fontsize=9)
    ax4.set_xlabel('Time (s)', color='white'); ax4.set_ylabel('Angle (°)', color='white')
    ax4.tick_params(colors='white', labelsize=7)

    # ── Plot 5: Threat vs Time ───────────────────────────────────
    ax5.cla()
    ax5.set_facecolor('black')
    ax5.grid(True, color='#2a2a2a')
    ax5.step(t, thr, where='post', color='white', linewidth=1.2)
    ax5.scatter(t, thr, c=[THREAT_COLORS[int(th)] for th in thr], s=18, zorder=3)
    ax5.scatter([t[-1]], [thr[-1]], c=cur_col, s=75, zorder=5, edgecolors='white', linewidths=1)
    ax5.set_ylim(-0.5, 3.5)
    ax5.set_yticks([0, 1, 2, 3])
    ax5.set_yticklabels(['SAFE', 'WARNING', 'DANGER', 'CRITICAL'], color='white', fontsize=7)
    ax5.set_title('THREAT LEVEL vs TIME', color='cyan', fontweight='bold', fontsize=9)
    ax5.set_xlabel('Time (s)', color='white')
    ax5.tick_params(colors='white', labelsize=7)

    # ── Plot 6: Stats Panel ──────────────────────────────────────
    ax6.cla()
    ax6.set_facecolor('black')
    ax6.axis('off')

    d_min   = float(np.min(dst))
    d_max   = float(np.max(dst))
    d_mean  = float(np.mean(dst))
    d_std   = float(np.std(dst))

    if len(dst) >= 5:
        trend = float(np.mean(np.diff(dst[-5:])))
    else:
        trend = 0.0
    behavior  = 'APPROACHING' if trend < -3 else ('LEAVING    ' if trend > 3 else 'STABLE     ')
    stability = 'HIGH  ' if d_std < 5 else ('MEDIUM' if d_std < 20 else 'LOW   ')

    score   = compute_threat_score(float(dst[-1]), cur_rate)
    rec_ang = float(np.degrees(np.arctan2(yc[-1], xc[-1])))

    stats = (
        f"╔══════════════════════════╗\n"
        f"║    ENGINEERING STATS     ║\n"
        f"╚══════════════════════════╝\n\n"
        f"  Min Distance  : {d_min:7.2f} cm\n"
        f"  Max Distance  : {d_max:7.2f} cm\n"
        f"  Mean Dist     : {d_mean:7.2f} cm\n"
        f"  Std Dev (σ)   : {d_std:7.2f} cm\n\n"
        f"  dD/dt Rate    : {cur_rate:+7.2f} cm/s\n"
        f"  Behavior      : {behavior}\n"
        f"  Stability     : {stability}\n\n"
        f"  X = r·cos(θ)  : {xc[-1]:7.2f} cm\n"
        f"  Y = r·sin(θ)  : {yc[-1]:7.2f} cm\n"
        f"  atan2(Y,X)    : {rec_ang:7.2f} °\n\n"
        f"  Threat Score  : {score:7.1f} / 100\n"
        f"  Samples       : {len(dst)}"
    )
    ax6.text(0.03, 0.98, stats, transform=ax6.transAxes,
             verticalalignment='top', color='white',
             fontfamily='monospace', fontsize=8)

    ax6.text(0.5, 0.04, f'▶  {THREAT_LABELS[cur_thr]}  ◀',
             transform=ax6.transAxes,
             ha='center', color=cur_col,
             fontfamily='monospace', fontsize=14, fontweight='bold')

    plt.draw()
    plt.pause(0.001)

# ================================================================
#  RUN RADAR
# ================================================================
def run_radar():
    global ser, angles, distances, timestamps, x_coords, y_coords, threats, rates

    angles = []; distances = []; timestamps = []
    x_coords = []; y_coords = []; threats = []; rates = []

    port = input("\n  Enter COM Port (e.g. COM3) > ").strip()
    if not port:
        port = 'COM3'

    print(f"\n  Connecting to {port}", end='', flush=True)
    try:
        ser = serial.Serial(port, BAUD_RATE, timeout=1)
        time.sleep(2)
        ser.flushInput()
    except Exception as e:
        print(f"\n  [ERROR] {e}")
        print("  Check Arduino connection and COM port.\n")
        return

    for _ in range(4):
        time.sleep(0.2)
        print('.', end='', flush=True)
    print("  CONNECTED\n")

    fig, axes = create_dashboard()
    plt.ion()
    plt.show()

    print(f"  {'Angle':6}  {'Dist':8}  {'Time':10}  {'X':8}  {'Y':8}  {'Rate':9}  Threat")
    print(f"  {'-'*65}")

    sample = 0
    try:
        while plt.fignum_exists(fig.number):
            if ser.in_waiting == 0:
                plt.pause(0.01)
                continue

            try:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
            except:
                continue

            parts = line.split(',')
            if len(parts) != 3:
                continue

            try:
                ang  = float(parts[0])
                dist = float(parts[1])
                t_ms = float(parts[2])
            except ValueError:
                continue

            dist = min(dist, MAX_RANGE)
            t_s  = t_ms / 1000.0

            # Trigonometric transform
            theta = np.deg2rad(ang)
            xc    = dist * np.cos(theta)
            yc    = dist * np.sin(theta)

            # Rate
            if len(distances) > 0 and len(timestamps) > 0:
                dt   = t_s - timestamps[-1]
                rate = (dist - distances[-1]) / dt if dt > 0 else 0.0
            else:
                rate = 0.0

            thr = classify_threat(dist, rate)

            angles.append(ang);      distances.append(dist)
            timestamps.append(t_s);  x_coords.append(xc)
            y_coords.append(yc);     threats.append(thr)
            rates.append(rate)

            # Trim buffer
            if len(angles) > BUFFER_SIZE:
                angles.pop(0);      distances.pop(0)
                timestamps.pop(0);  x_coords.pop(0)
                y_coords.pop(0);    threats.pop(0)
                rates.pop(0)

            sample += 1
            if sample % 5 == 0:
                print(f"  {ang:6.1f}  {dist:8.2f}  {t_s:10.3f}  "
                      f"{xc:8.1f}  {yc:8.1f}  {rate:+9.2f}  {THREAT_LABELS[thr]}")

            if sample % 2 == 0:
                update_plots(axes, sample)

    except KeyboardInterrupt:
        print("\n  [--] Scan stopped by user.")
    finally:
        if ser and ser.is_open:
            ser.close()
        print(f"  Session ended. Total samples: {sample}\n")

# ================================================================
#  MAIN
# ================================================================
def main():
    boot_screen()
    while True:
        show_menu()
        cmd = input("  COMMAND > ").strip()

        if   cmd == '1': run_radar()
        elif cmd == '2': list_ports()
        elif cmd == '3': show_wiring()
        elif cmd == '4': show_math()
        elif cmd == '5': show_about()
        elif cmd == '0':
            print("\n  ╔══════════════════════════════╗")
            print("  ║   RADAR SYSTEM SHUTDOWN ...  ║")
            print("  ╚══════════════════════════════╝\n")
            break
        else:
            print("\n  [!] Unknown command. Enter 0-5.\n")

if __name__ == '__main__':
    main()
