% ================================================================
%  INTELLIGENT RADAR SYSTEM — Full Interactive CLI + Visualization
% ================================================================
clear; clc; close all;

%% ── BOOT SCREEN ─────────────────────────────────────────────────
bootScreen();
pause(1.5);

%% ── COMMAND MENU ────────────────────────────────────────────────
while true
    showMenu();
    cmd = strtrim(input('  COMMAND > ', 's'));

    switch lower(cmd)

        case '1'   % Start Radar
            port = strtrim(input('  Enter COM Port (e.g. COM3) > ', 's'));
            if isempty(port), port = 'COM3'; end
            fprintf('\n  [>>] Launching radar on %s ...\n\n', port);
            pause(0.8);
            runRadar(port);

        case '2'   % COM Port Info
            listPorts();

        case '3'   % How to wire
            showWiring();

        case '4'   % Math formulas
            showMath();

        case '5'   % About
            showAbout();

        case '0'   % Exit
            clc;
            fprintf('\n');
            fprintf('  ╔══════════════════════════════╗\n');
            fprintf('  ║   RADAR SYSTEM SHUTDOWN ...  ║\n');
            fprintf('  ╚══════════════════════════════╝\n\n');
            break;

        otherwise
            fprintf('\n  [!] Unknown command. Please enter 0-5.\n\n');
    end
end

% ================================================================
%  BOOT SCREEN
% ================================================================
function bootScreen()
    clc;
    fprintf('\n\n\n');
    fprintf('  ██████╗  █████╗ ██████╗  █████╗ ██████╗ \n');
    fprintf('  ██╔══██╗██╔══██╗██╔══██╗██╔══██╗██╔══██╗\n');
    fprintf('  ██████╔╝███████║██║  ██║███████║██████╔╝\n');
    fprintf('  ██╔══██╗██╔══██║██║  ██║██╔══██║██╔══██╗\n');
    fprintf('  ██║  ██║██║  ██║██████╔╝██║  ██║██║  ██║\n');
    fprintf('  ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝\n');
    fprintf('\n');
    fprintf('  ┌─────────────────────────────────────────────┐\n');
    fprintf('  │   INTELLIGENT RADAR SYSTEM  v1.0            │\n');
    fprintf('  │   Arduino + MATLAB | Real-Time Analysis      │\n');
    fprintf('  │   HC-SR04 | Servo | LCD | Buzzer             │\n');
    fprintf('  └─────────────────────────────────────────────┘\n');
    fprintf('\n');
    fprintf('  Initializing system');
    for i = 1:5
        fprintf('.');
        pause(0.3);
    end
    fprintf('  READY\n\n');
end

% ================================================================
%  MAIN MENU
% ================================================================
function showMenu()
    fprintf('  ╔══════════════════════════════════════════╗\n');
    fprintf('  ║            MAIN MENU                    ║\n');
    fprintf('  ╠══════════════════════════════════════════╣\n');
    fprintf('  ║  [1]  Start Radar Scan                  ║\n');
    fprintf('  ║  [2]  List Available COM Ports           ║\n');
    fprintf('  ║  [3]  Wiring Guide                      ║\n');
    fprintf('  ║  [4]  Math Formulas Reference            ║\n');
    fprintf('  ║  [5]  About System                      ║\n');
    fprintf('  ║  [0]  Exit                              ║\n');
    fprintf('  ╚══════════════════════════════════════════╝\n');
end

% ================================================================
%  LIST COM PORTS
% ================================================================
function listPorts()
    fprintf('\n  ┌─────────────────────────────┐\n');
    fprintf('  │   Available Serial Ports     │\n');
    fprintf('  └─────────────────────────────┘\n');
    try
        ports = serialportlist("available");
        if isempty(ports)
            fprintf('  [!] No COM ports found.\n');
            fprintf('  [?] Make sure Arduino is connected via USB.\n');
        else
            for i = 1:length(ports)
                fprintf('  [%d] %s\n', i, ports(i));
            end
        end
    catch
        fprintf('  [!] Could not query serial ports.\n');
    end
    fprintf('\n');
end

% ================================================================
%  WIRING GUIDE
% ================================================================
function showWiring()
    clc;
    fprintf('\n');
    fprintf('  ╔══════════════════════════════════════════════╗\n');
    fprintf('  ║            WIRING GUIDE                     ║\n');
    fprintf('  ╚══════════════════════════════════════════════╝\n\n');
    fprintf('  HC-SR04 Ultrasonic:\n');
    fprintf('    VCC  →  5V\n');
    fprintf('    GND  →  GND\n');
    fprintf('    TRIG →  Pin 9\n');
    fprintf('    ECHO →  Pin 10\n\n');
    fprintf('  Servo Motor SG90:\n');
    fprintf('    RED    →  5V\n');
    fprintf('    BROWN  →  GND\n');
    fprintf('    ORANGE →  Pin 6  (PWM)\n\n');
    fprintf('  LCD 16x2 (I2C):\n');
    fprintf('    VCC  →  5V\n');
    fprintf('    GND  →  GND\n');
    fprintf('    SDA  →  A4\n');
    fprintf('    SCL  →  A5\n\n');
    fprintf('  Buzzer:\n');
    fprintf('    (+)  →  Pin 8\n');
    fprintf('    (-)  →  GND\n\n');
    fprintf('  Press Enter to return to menu...\n');
    input('');
    clc;
end

% ================================================================
%  MATH REFERENCE
% ================================================================
function showMath()
    clc;
    fprintf('\n');
    fprintf('  ╔══════════════════════════════════════════════╗\n');
    fprintf('  ║         MATHEMATICAL MODELS                 ║\n');
    fprintf('  ╚══════════════════════════════════════════════╝\n\n');
    fprintf('  Polar to Cartesian:\n');
    fprintf('    x = r * cos(theta)\n');
    fprintf('    y = r * sin(theta)\n');
    fprintf('    tan(theta) = y / x\n\n');
    fprintf('  Rate of Change:\n');
    fprintf('    dD/dt = (D2 - D1) / (t2 - t1)   [cm/s]\n\n');
    fprintf('  Threat Score (0-100):\n');
    fprintf('    prox_score = 100 - (D / D_max) * 100\n');
    fprintf('    vel_bonus  = clamp(-rate * 1.5, 0, 30)\n');
    fprintf('    score = clamp(prox_score + vel_bonus, 0, 100)\n\n');
    fprintf('  Threat Levels:\n');
    fprintf('    D > 150 cm  →  SAFE\n');
    fprintf('    D > 100 cm  →  WARNING\n');
    fprintf('    D >  50 cm  →  DANGER\n');
    fprintf('    D <=  50 cm →  CRITICAL\n\n');
    fprintf('  Press Enter to return to menu...\n');
    input('');
    clc;
end

% ================================================================
%  ABOUT
% ================================================================
function showAbout()
    clc;
    fprintf('\n');
    fprintf('  ╔══════════════════════════════════════════════╗\n');
    fprintf('  ║              ABOUT SYSTEM                   ║\n');
    fprintf('  ╚══════════════════════════════════════════════╝\n\n');
    fprintf('  System     : Intelligent Radar System v1.0\n');
    fprintf('  Platform   : Arduino UNO/NANO + MATLAB\n');
    fprintf('  Sensor     : HC-SR04 (2cm - 400cm)\n');
    fprintf('  Sweep      : 0 to 180 degrees, step 2 deg\n');
    fprintf('  Baud Rate  : 9600\n');
    fprintf('  Visualize  : 5 real-time engineering plots\n');
    fprintf('  Analysis   : Polar/Cartesian, threat, rate\n\n');
    fprintf('  Serial Format sent by Arduino:\n');
    fprintf('    angle,distance_cm,timestamp_ms\n');
    fprintf('    Example: 45,87.43,12345\n\n');
    fprintf('  Press Enter to return to menu...\n');
    input('');
    clc;
end

% ================================================================
%  RUN RADAR — Main Acquisition & Visualization
% ================================================================
function runRadar(COM_PORT)

    BAUD_RATE   = 9600;
    MAX_RANGE   = 400;
    BUFFER_SIZE = 500;
    PLOT_EVERY  = 2;

    % Serial connect
    fprintf('  Connecting');
    try
        s = serialport(COM_PORT, BAUD_RATE);
        configureTerminator(s, "LF");
        flush(s);
    catch ME
        fprintf('\n  [ERROR] %s\n', ME.message);
        fprintf('  Check that Arduino is connected and port is correct.\n\n');
        return;
    end
    for i = 1:4, fprintf('.'); pause(0.2); end
    fprintf('  CONNECTED\n\n');

    % Buffers
    angles     = nan(1, BUFFER_SIZE);
    distances  = nan(1, BUFFER_SIZE);
    timestamps = nan(1, BUFFER_SIZE);
    x_buf      = nan(1, BUFFER_SIZE);
    y_buf      = nan(1, BUFFER_SIZE);
    threat_buf = zeros(1, BUFFER_SIZE);
    rate_buf   = zeros(1, BUFFER_SIZE);
    global_idx = 0;
    sample_count = 0;

    % Figure
    fig = figure( ...
        'Name',          'INTELLIGENT RADAR SYSTEM', ...
        'Color',         'k', ...
        'NumberTitle',   'off', ...
        'Units',         'normalized', ...
        'OuterPosition', [0 0 1 1]);

    annotation(fig,'textbox',[0 0.96 1 0.04], ...
        'String', '◈  INTELLIGENT RADAR SYSTEM  |  Real-Time Engineering Dashboard  ◈', ...
        'HorizontalAlignment','center','VerticalAlignment','middle', ...
        'Color','cyan','FontName','Consolas','FontSize',11,'FontWeight','bold', ...
        'EdgeColor','none','BackgroundColor','k');

    ax1 = subplot(2,3,1);
    ax2 = subplot(2,3,2);
    ax3 = subplot(2,3,3);
    ax4 = subplot(2,3,4);
    ax5 = subplot(2,3,5);
    ax6 = subplot(2,3,6);
    arrayfun(@darkAxes, [ax1 ax2 ax3 ax4 ax5 ax6]);

    fprintf('  %-6s  %-8s  %-10s  %-8s  %-8s  %-9s  %s\n', ...
        'Angle','Dist(cm)','Time(s)','X(cm)','Y(cm)','Rate cm/s','Threat');
    fprintf('  %s\n', repmat('-', 1, 65));

    % Main loop
    while ishandle(fig)
        try
            raw = readline(s);
        catch
            break;
        end

        parts = strsplit(strtrim(raw), ',');
        if numel(parts) ~= 3, continue; end

        ang  = str2double(parts{1});
        dist = str2double(parts{2});
        t_ms = str2double(parts{3});

        if any(isnan([ang dist t_ms])), continue; end
        dist = min(dist, MAX_RANGE);

        global_idx   = global_idx + 1;
        sample_count = sample_count + 1;
        buf_i = mod(global_idx - 1, BUFFER_SIZE) + 1;

        % Trigonometric transform
        theta_rad     = deg2rad(ang);
        xc            = dist * cos(theta_rad);
        yc            = dist * sin(theta_rad);

        % Store
        angles(buf_i)     = ang;
        distances(buf_i)  = dist;
        timestamps(buf_i) = t_ms / 1000;
        x_buf(buf_i)      = xc;
        y_buf(buf_i)      = yc;

        % Rate dD/dt
        prev_i = mod(global_idx - 2, BUFFER_SIZE) + 1;
        if global_idx > 1 && ~isnan(distances(prev_i))
            dt = timestamps(buf_i) - timestamps(prev_i);
            rate = (dt > 0) * (distances(buf_i) - distances(prev_i)) / max(dt, 0.001);
        else
            rate = 0;
        end
        rate_buf(buf_i) = rate;

        % Threat
        thr = classifyThreat(dist, rate);
        threat_buf(buf_i) = thr;

        % Console
        if mod(sample_count, 5) == 0
            LABELS = {'SAFE','WARNING','DANGER','CRITICAL'};
            fprintf('  %-6.1f  %-8.2f  %-10.3f  %-8.1f  %-8.1f  %-9.2f  %s\n', ...
                ang, dist, t_ms/1000, xc, yc, rate, LABELS{thr+1});
        end

        % Plots
        if mod(sample_count, PLOT_EVERY) == 0
            renderDashboard(ax1,ax2,ax3,ax4,ax5,ax6, ...
                angles,distances,timestamps,x_buf,y_buf, ...
                threat_buf,rate_buf,buf_i,global_idx,MAX_RANGE,BUFFER_SIZE,rate);
        end
    end

    if exist('s','var'), clear s; end
    fprintf('\n  [--] Session ended. Samples: %d\n\n', global_idx);
end

% ================================================================
%  THREAT CLASSIFIER
% ================================================================
function thr = classifyThreat(dist, rate)
    if     dist > 150, base = 0;
    elseif dist > 100, base = 1;
    elseif dist >  50, base = 2;
    else,              base = 3;
    end
    if rate < -20 && base < 3
        base = base + 1;
    end
    thr = base;
end

% ================================================================
%  DARK AXES STYLE
% ================================================================
function darkAxes(ax)
    set(ax, 'Color','k','XColor','w','YColor','w', ...
        'GridColor',[0.25 0.25 0.25],'GridAlpha',0.6, ...
        'FontName','Consolas','FontSize',7.5);
    grid(ax,'on');
end

% ================================================================
%  RENDER DASHBOARD — 5 Plots + Stats
% ================================================================
function renderDashboard(ax1,ax2,ax3,ax4,ax5,ax6, ...
        angles,distances,timestamps,x_buf,y_buf, ...
        threat_buf,rate_buf,buf_i,global_idx,MAX_RANGE,BUFFER_SIZE,cur_rate)

    n = min(global_idx, BUFFER_SIZE);
    if global_idx <= BUFFER_SIZE
        ord = 1:n;
    else
        ord = [buf_i+1:BUFFER_SIZE, 1:buf_i];
    end

    ang = angles(ord);    dst = distances(ord);
    t   = timestamps(ord); xc  = x_buf(ord);
    yc  = y_buf(ord);     thr = threat_buf(ord);

    ok  = ~isnan(ang) & ~isnan(dst);
    ang = ang(ok); dst = dst(ok); t = t(ok);
    xc  = xc(ok);  yc  = yc(ok); thr = thr(ok);
    if isempty(ang), return; end

    COLORS = [0.0 0.9 0.0; 0.9 0.9 0.0; 1.0 0.5 0.0; 1.0 0.0 0.0];
    LABELS = {'SAFE','WARNING','DANGER','CRITICAL'};
    cur_col = COLORS(thr(end)+1, :);

    % ── Plot 1: Polar ────────────────────────────────────────────
    cla(ax1); hold(ax1,'on');
    th = linspace(0, pi, 200);
    for r = [50 100 150 200 300 MAX_RANGE]
        plot(ax1, r*cos(th), r*sin(th), ':', 'Color',[0.27 0.27 0.27],'LineWidth',0.6);
        text(ax1, -r+3, 6, sprintf('%d',r),'Color',[0.4 0.4 0.4],'FontSize',6,'FontName','Consolas');
    end
    for a = 0:30:180
        ar = deg2rad(a);
        plot(ax1,[0 MAX_RANGE*cos(ar)],[0 MAX_RANGE*sin(ar)],':','Color',[0.2 0.2 0.2]);
        text(ax1,(MAX_RANGE+18)*cos(ar),(MAX_RANGE+18)*sin(ar), ...
            sprintf('%d°',a),'Color',[0.38 0.38 0.38],'FontSize',6,'HorizontalAlignment','center');
    end
    for i = 1:length(ang)
        scatter(ax1, dst(i)*cosd(ang(i)), dst(i)*sind(ang(i)), ...
            18, COLORS(thr(i)+1,:),'filled','MarkerEdgeColor','none');
    end
    xb = dst(end)*cosd(ang(end)); yb = dst(end)*sind(ang(end));
    plot(ax1,[0 xb],[0 yb],'-','Color',[0 0.8 0],'LineWidth',2);
    scatter(ax1,xb,yb,75,cur_col,'filled','MarkerEdgeColor','w','LineWidth',1);
    scatter(ax1,0,0,55,'w','filled');
    xlim(ax1,[-MAX_RANGE MAX_RANGE]); ylim(ax1,[0 MAX_RANGE]);
    title(ax1,'POLAR RADAR VIEW','Color','c','FontWeight','bold','FontSize',9);
    xlabel(ax1,'X (cm)','Color','w'); ylabel(ax1,'Y (cm)','Color','w');

    % ── Plot 2: Cartesian ────────────────────────────────────────
    cla(ax2); hold(ax2,'on');
    xline(ax2,0,':','Color',[0.3 0.3 0.3]);
    yline(ax2,0,':','Color',[0.3 0.3 0.3]);
    for i = 1:length(xc)
        scatter(ax2,xc(i),yc(i),18,COLORS(thr(i)+1,:),'filled');
    end
    scatter(ax2,xc(end),yc(end),75,cur_col,'filled','MarkerEdgeColor','w','LineWidth',1.2);
    xlim(ax2,[-MAX_RANGE MAX_RANGE]); ylim(ax2,[0 MAX_RANGE]);
    title(ax2,'CARTESIAN TARGET MAP','Color','c','FontWeight','bold','FontSize',9);
    xlabel(ax2,'X = r·cos(θ)  [cm]','Color','w'); ylabel(ax2,'Y = r·sin(θ)  [cm]','Color','w');
    set(ax2,'Color','k','XColor','w','YColor','w'); grid(ax2,'on');

    % ── Plot 3: Distance vs Time ─────────────────────────────────
    cla(ax3); hold(ax3,'on');
    if length(t) >= 2
        fill(ax3,[t(1) t(end) t(end) t(1)],[0 0 50 50],'r','FaceAlpha',0.08,'EdgeColor','none');
        fill(ax3,[t(1) t(end) t(end) t(1)],[50 50 100 100],[1 0.5 0],'FaceAlpha',0.08,'EdgeColor','none');
        fill(ax3,[t(1) t(end) t(end) t(1)],[100 100 150 150],'y','FaceAlpha',0.08,'EdgeColor','none');
    end
    yline(ax3,150,'--','Color','g','LineWidth',0.8);
    yline(ax3,100,'--','Color','y','LineWidth',0.8);
    yline(ax3, 50,'--','Color','r','LineWidth',0.8);
    plot(ax3,t,dst,'-','Color','cyan','LineWidth',1.4);
    scatter(ax3,t(end),dst(end),60,cur_col,'filled');
    ylim(ax3,[0 MAX_RANGE]);
    title(ax3,'DISTANCE vs TIME','Color','c','FontWeight','bold','FontSize',9);
    xlabel(ax3,'Time (s)','Color','w'); ylabel(ax3,'Distance (cm)','Color','w');
    set(ax3,'Color','k','XColor','w','YColor','w'); grid(ax3,'on');

    % ── Plot 4: Angle vs Time ────────────────────────────────────
    cla(ax4); hold(ax4,'on');
    plot(ax4,t,ang,'-','Color',[0.7 0.4 1],'LineWidth',1.4);
    scatter(ax4,t(end),ang(end),60,'w','filled');
    ylim(ax4,[-5 185]); yticks(ax4,0:30:180);
    title(ax4,'ANGLE vs TIME','Color','c','FontWeight','bold','FontSize',9);
    xlabel(ax4,'Time (s)','Color','w'); ylabel(ax4,'Angle (°)','Color','w');
    set(ax4,'Color','k','XColor','w','YColor','w'); grid(ax4,'on');

    % ── Plot 5: Threat vs Time ───────────────────────────────────
    cla(ax5); hold(ax5,'on');
    stairs(ax5,t,thr,'-','Color','w','LineWidth',1.2);
    for i = 1:length(t)
        scatter(ax5,t(i),thr(i),20,COLORS(thr(i)+1,:),'filled');
    end
    scatter(ax5,t(end),thr(end),75,cur_col,'filled','MarkerEdgeColor','w','LineWidth',1);
    ylim(ax5,[-0.5 3.5]); yticks(ax5,0:3); yticklabels(ax5,LABELS);
    title(ax5,'THREAT LEVEL vs TIME','Color','c','FontWeight','bold','FontSize',9);
    xlabel(ax5,'Time (s)','Color','w');
    set(ax5,'Color','k','XColor','w','YColor','w','YTickLabelColor','w'); grid(ax5,'on');

    % ── Plot 6: Stats Panel ──────────────────────────────────────
    cla(ax6); set(ax6,'Visible','off','Color','k');

    d_min  = min(dst);  d_max = max(dst);
    d_mean = mean(dst); d_std = std(dst);

    if length(dst) >= 5
        trend = mean(diff(dst(max(1,end-4):end)));
    else
        trend = 0;
    end
    if     trend < -3,  behavior = 'APPROACHING';
    elseif trend >  3,  behavior = 'LEAVING    ';
    else,               behavior = 'STABLE     ';
    end

    if     d_std < 5,   stability = 'HIGH  ';
    elseif d_std < 20,  stability = 'MEDIUM';
    else,               stability = 'LOW   ';
    end

    prox_score   = max(0, 100 - (dst(end)/MAX_RANGE)*100);
    vel_bonus    = max(0, min(30, -cur_rate * 1.5));
    threat_score = min(100, prox_score + vel_bonus);
    rec_ang      = rad2deg(atan2(yc(end), xc(end)));

    lines = {
        '╔══════════════════════════╗'
        '║    ENGINEERING STATS     ║'
        '╚══════════════════════════╝'
        ''
        sprintf('  Min Distance  : %7.2f cm',   d_min)
        sprintf('  Max Distance  : %7.2f cm',   d_max)
        sprintf('  Mean Dist     : %7.2f cm',   d_mean)
        sprintf('  Std Dev (σ)   : %7.2f cm',   d_std)
        ''
        sprintf('  dD/dt Rate    : %+7.2f cm/s', cur_rate)
        sprintf('  Behavior      : %s',           behavior)
        sprintf('  Stability     : %s',           stability)
        ''
        sprintf('  X = r·cos(θ)  : %7.2f cm',   xc(end))
        sprintf('  Y = r·sin(θ)  : %7.2f cm',   yc(end))
        sprintf('  atan2(Y,X)    : %7.2f °',    rec_ang)
        ''
        sprintf('  Threat Score  : %7.1f / 100', threat_score)
        sprintf('  Samples       : %d',           length(dst))
    };

    text(ax6, 0.03, 1.0, lines, ...
        'Units','normalized','VerticalAlignment','top', ...
        'FontName','Consolas','FontSize',8,'Color','w','BackgroundColor','k');

    text(ax6, 0.5, 0.06, sprintf('▶  %s  ◀', LABELS{thr(end)+1}), ...
        'Units','normalized','HorizontalAlignment','center', ...
        'FontName','Consolas','FontSize',14,'FontWeight','bold','Color',cur_col);

    drawnow limitrate;
end
