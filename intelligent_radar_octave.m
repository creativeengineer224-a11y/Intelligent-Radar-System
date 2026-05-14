% ================================================================
%  INTELLIGENT RADAR SYSTEM — GNU Octave Version
%  Install package first:  pkg install -forge instrument-control
%  Then run this file in Octave
% ================================================================

clear; clc; close all;

%% ── BOOT SCREEN ─────────────────────────────────────────────────
bootScreen();
pause(1.5);

%% ── MAIN MENU ───────────────────────────────────────────────────
while true
    showMenu();
    cmd = strtrim(input('  COMMAND > ', 's'));

    switch lower(cmd)
        case '1'
            port = strtrim(input('  Enter COM Port (e.g. COM3) > ', 's'));
            if isempty(port), port = 'COM3'; end
            fprintf('\n  [>>] Launching radar on %s ...\n\n', port);
            pause(0.8);
            runRadar(port);

        case '2'
            fprintf('\n  [?] In Octave, check your port in Device Manager.\n');
            fprintf('  Usually: COM3, COM4, COM5 on Windows\n\n');

        case '3'
            showWiring();

        case '4'
            showMath();

        case '5'
            showAbout();

        case '0'
            clc;
            fprintf('\n  ╔══════════════════════════════╗\n');
            fprintf('  ║   RADAR SYSTEM SHUTDOWN ...  ║\n');
            fprintf('  ╚══════════════════════════════╝\n\n');
            break;

        otherwise
            fprintf('\n  [!] Unknown command. Enter 0-5.\n\n');
    end
end

% ================================================================
function bootScreen()
    clc;
    fprintf('\n\n');
    fprintf('  ██████╗  █████╗ ██████╗  █████╗ ██████╗ \n');
    fprintf('  ██╔══██╗██╔══██╗██╔══██╗██╔══██╗██╔══██╗\n');
    fprintf('  ██████╔╝███████║██║  ██║███████║██████╔╝\n');
    fprintf('  ██╔══██╗██╔══██║██║  ██║██╔══██║██╔══██╗\n');
    fprintf('  ██║  ██║██║  ██║██████╔╝██║  ██║██║  ██║\n');
    fprintf('  ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝\n\n');
    fprintf('  ┌──────────────────────────────────────────────┐\n');
    fprintf('  │   INTELLIGENT RADAR SYSTEM  v1.0  [Octave]   │\n');
    fprintf('  │   Arduino + Octave | Real-Time Analysis       │\n');
    fprintf('  └──────────────────────────────────────────────┘\n\n');
    fprintf('  Initializing');
    for i = 1:5
        fprintf('.');
        pause(0.3);
    end
    fprintf('  READY\n\n');
end

% ================================================================
function showMenu()
    fprintf('  ╔══════════════════════════════════════════╗\n');
    fprintf('  ║            MAIN MENU                    ║\n');
    fprintf('  ╠══════════════════════════════════════════╣\n');
    fprintf('  ║  [1]  Start Radar Scan                  ║\n');
    fprintf('  ║  [2]  List COM Ports (info)             ║\n');
    fprintf('  ║  [3]  Wiring Guide                      ║\n');
    fprintf('  ║  [4]  Math Formulas Reference            ║\n');
    fprintf('  ║  [5]  About System                      ║\n');
    fprintf('  ║  [0]  Exit                              ║\n');
    fprintf('  ╚══════════════════════════════════════════╝\n');
end

% ================================================================
function showWiring()
    fprintf('\n  HC-SR04: VCC→5V  GND→GND  TRIG→9  ECHO→10\n');
    fprintf('  Servo:   RED→5V  BROWN→GND  ORANGE→Pin6\n');
    fprintf('  LCD I2C: VCC→5V  GND→GND  SDA→A4  SCL→A5\n');
    fprintf('  Buzzer:  (+)→Pin8  (-)→GND\n\n');
    input('  Press Enter to return...', 's');
end

% ================================================================
function showMath()
    fprintf('\n  x = r * cos(theta)\n');
    fprintf('  y = r * sin(theta)\n');
    fprintf('  tan(theta) = y/x  →  theta = atan2(y,x)\n');
    fprintf('  dD/dt = (D2-D1)/(t2-t1)  [cm/s]\n\n');
    input('  Press Enter to return...', 's');
end

% ================================================================
function showAbout()
    fprintf('\n  Intelligent Radar System v1.0 [Octave]\n');
    fprintf('  Serial format: angle,distance_cm,timestamp_ms\n\n');
    input('  Press Enter to return...', 's');
end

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
function darkAxes(ax)
    set(ax, 'Color','k','XColor','w','YColor','w',
        'GridColor',[0.25 0.25 0.25],'FontSize',7);
    grid(ax,'on');
end

% ================================================================
function runRadar(COM_PORT)
    BAUD_RATE   = 9600;
    MAX_RANGE   = 400;
    BUFFER_SIZE = 500;

    % Load serial package
    try
        pkg load instrument-control;
    catch
        fprintf('\n  [ERROR] instrument-control package not installed.\n');
        fprintf('  Run:  pkg install -forge instrument-control\n\n');
        return;
    end

    % Open serial port
    fprintf('  Connecting');
    try
        s = serial(COM_PORT, 'baudrate', BAUD_RATE);
        fopen(s);
    catch ME
        fprintf('\n  [ERROR] %s\n', ME.message);
        fprintf('  Check Arduino is connected and port is correct.\n\n');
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

    COLORS = [0.0 0.9 0.0; 0.9 0.9 0.0; 1.0 0.5 0.0; 1.0 0.0 0.0];
    LABELS = {'SAFE','WARNING','DANGER','CRITICAL'};

    % Figure
    fig = figure('Name','INTELLIGENT RADAR SYSTEM','Color','k',
                 'NumberTitle','off');
    set(fig,'units','normalized','outerposition',[0 0 1 1]);

    ax1 = subplot(2,3,1); ax2 = subplot(2,3,2); ax3 = subplot(2,3,3);
    ax4 = subplot(2,3,4); ax5 = subplot(2,3,5); ax6 = subplot(2,3,6);
    cellfun(@darkAxes, {ax1,ax2,ax3,ax4,ax5,ax6});

    fprintf('  %-6s  %-8s  %-10s  %-8s  %-8s  %-9s  %s\n', ...
        'Angle','Dist','Time(s)','X','Y','Rate','Threat');
    fprintf('  %s\n', repmat('-',1,65));

    while ishandle(fig)
        try
            line = fgetl(s);
        catch
            break;
        end
        if ~ischar(line), continue; end

        parts = strsplit(strtrim(line), ',');
        if numel(parts) ~= 3, continue; end

        ang  = str2double(parts{1});
        dist = str2double(parts{2});
        t_ms = str2double(parts{3});

        if any(isnan([ang dist t_ms])), continue; end
        dist = min(dist, MAX_RANGE);

        global_idx   = global_idx + 1;
        sample_count = sample_count + 1;
        buf_i = mod(global_idx-1, BUFFER_SIZE) + 1;

        theta_rad = ang * pi / 180;
        xc = dist * cos(theta_rad);
        yc = dist * sin(theta_rad);

        angles(buf_i)     = ang;
        distances(buf_i)  = dist;
        timestamps(buf_i) = t_ms / 1000;
        x_buf(buf_i)      = xc;
        y_buf(buf_i)      = yc;

        prev_i = mod(global_idx-2, BUFFER_SIZE) + 1;
        if global_idx > 1 && ~isnan(distances(prev_i))
            dt = timestamps(buf_i) - timestamps(prev_i);
            if dt > 0
                rate = (distances(buf_i) - distances(prev_i)) / dt;
            else
                rate = 0;
            end
        else
            rate = 0;
        end
        rate_buf(buf_i)   = rate;
        thr               = classifyThreat(dist, rate);
        threat_buf(buf_i) = thr;

        if mod(sample_count, 5) == 0
            fprintf('  %-6.1f  %-8.2f  %-10.3f  %-8.1f  %-8.1f  %-9.2f  %s\n', ...
                ang, dist, t_ms/1000, xc, yc, rate, LABELS{thr+1});
        end

        if mod(sample_count, 2) == 0
            n = min(global_idx, BUFFER_SIZE);
            if global_idx <= BUFFER_SIZE
                ord = 1:n;
            else
                ord = [buf_i+1:BUFFER_SIZE, 1:buf_i];
            end

            a = angles(ord);    d = distances(ord);    tt = timestamps(ord);
            xo = x_buf(ord);    yo = y_buf(ord);
            th = threat_buf(ord);
            ok = ~isnan(a) & ~isnan(d);
            a=a(ok); d=d(ok); tt=tt(ok); xo=xo(ok); yo=yo(ok); th=th(ok);
            if isempty(a), continue; end

            cur_col = COLORS(th(end)+1,:);

            % ── Polar ────────────────────────────────────────────
            cla(ax1); hold(ax1,'on');
            theta_r = linspace(0, pi, 200);
            for r = [50 100 150 200 300 MAX_RANGE]
                plot(ax1,r*cos(theta_r),r*sin(theta_r),':','Color',[0.28 0.28 0.28]);
            end
            for aa = 0:30:180
                ar = aa*pi/180;
                plot(ax1,[0 MAX_RANGE*cos(ar)],[0 MAX_RANGE*sin(ar)],':','Color',[0.2 0.2 0.2]);
            end
            for i = 1:length(a)
                scatter(ax1,d(i)*cosd(a(i)),d(i)*sind(a(i)),18,COLORS(th(i)+1,:),'filled');
            end
            xb=d(end)*cosd(a(end)); yb=d(end)*sind(a(end));
            plot(ax1,[0 xb],[0 yb],'-','Color',[0 0.8 0],'LineWidth',2);
            scatter(ax1,xb,yb,70,cur_col,'filled');
            xlim(ax1,[-MAX_RANGE MAX_RANGE]); ylim(ax1,[0 MAX_RANGE]);
            title(ax1,'POLAR RADAR VIEW','Color','c','FontWeight','bold');
            xlabel(ax1,'X (cm)','Color','w'); ylabel(ax1,'Y (cm)','Color','w');

            % ── Cartesian ────────────────────────────────────────
            cla(ax2); hold(ax2,'on');
            for i=1:length(xo)
                scatter(ax2,xo(i),yo(i),18,COLORS(th(i)+1,:),'filled');
            end
            scatter(ax2,xo(end),yo(end),70,cur_col,'filled');
            xlim(ax2,[-MAX_RANGE MAX_RANGE]); ylim(ax2,[0 MAX_RANGE]);
            title(ax2,'CARTESIAN MAP','Color','c','FontWeight','bold');
            xlabel(ax2,'X=r*cos(θ)','Color','w'); ylabel(ax2,'Y=r*sin(θ)','Color','w');
            set(ax2,'Color','k','XColor','w','YColor','w'); grid(ax2,'on');

            % ── Distance vs Time ─────────────────────────────────
            cla(ax3); hold(ax3,'on');
            yline(ax3,150,'--','Color','g'); yline(ax3,100,'--','Color','y');
            yline(ax3,50,'--','Color','r');
            plot(ax3,tt,d,'-','Color','cyan','LineWidth',1.4);
            scatter(ax3,tt(end),d(end),60,cur_col,'filled');
            ylim(ax3,[0 MAX_RANGE]);
            title(ax3,'DISTANCE vs TIME','Color','c','FontWeight','bold');
            xlabel(ax3,'Time (s)','Color','w'); ylabel(ax3,'Dist (cm)','Color','w');
            set(ax3,'Color','k','XColor','w','YColor','w'); grid(ax3,'on');

            % ── Angle vs Time ─────────────────────────────────────
            cla(ax4); hold(ax4,'on');
            plot(ax4,tt,a,'-','Color',[0.7 0.4 1],'LineWidth',1.4);
            ylim(ax4,[-5 185]);
            title(ax4,'ANGLE vs TIME','Color','c','FontWeight','bold');
            xlabel(ax4,'Time (s)','Color','w'); ylabel(ax4,'Angle (deg)','Color','w');
            set(ax4,'Color','k','XColor','w','YColor','w'); grid(ax4,'on');

            % ── Threat vs Time ────────────────────────────────────
            cla(ax5); hold(ax5,'on');
            stairs(ax5,tt,th,'-','Color','w','LineWidth',1.2);
            scatter(ax5,tt(end),th(end),70,cur_col,'filled');
            ylim(ax5,[-0.5 3.5]); yticks(ax5,0:3);
            yticklabels(ax5,LABELS);
            title(ax5,'THREAT vs TIME','Color','c','FontWeight','bold');
            xlabel(ax5,'Time (s)','Color','w');
            set(ax5,'Color','k','XColor','w','YColor','w','YTickLabelColor','w'); grid(ax5,'on');

            % ── Stats ─────────────────────────────────────────────
            cla(ax6); set(ax6,'Visible','off','Color','k');
            prox = max(0, 100-(d(end)/MAX_RANGE)*100);
            vel  = max(0, min(30, -rate*1.5));
            sc   = min(100, prox+vel);
            if     std(d)<5,  stab='HIGH  ';
            elseif std(d)<20, stab='MEDIUM';
            else,             stab='LOW   '; end
            if     rate<-3, beh='APPROACHING';
            elseif rate>3,  beh='LEAVING    ';
            else,           beh='STABLE     '; end

            txt = sprintf(
                '╔═══════════════════════╗\n║   ENGINEERING STATS   ║\n╚═══════════════════════╝\n\n  Min: %6.2f cm   Max: %6.2f cm\n  Mean: %6.2f  Std: %6.2f\n\n  dD/dt: %+6.2f cm/s\n  Behavior: %s\n  Stability: %s\n\n  X: %6.2f cm\n  Y: %6.2f cm\n  Angle(atan2): %6.2f deg\n\n  Score: %5.1f / 100\n  Samples: %d', ...
                min(d), max(d), mean(d), std(d), ...
                rate, beh, stab, xo(end), yo(end), ...
                rad2deg(atan2(yo(end),xo(end))), sc, length(d));

            text(ax6,0.03,0.98,txt,'Units','normalized','VerticalAlignment','top', ...
                'FontName','Courier','FontSize',8,'Color','w');
            text(ax6,0.5,0.06,sprintf('>>> %s <<<',LABELS{th(end)+1}), ...
                'Units','normalized','HorizontalAlignment','center', ...
                'FontSize',13,'FontWeight','bold','Color',cur_col);

            drawnow;
        end
    end

    fclose(s); delete(s);
    fprintf('\n  Session ended. Samples: %d\n\n', global_idx);
end
