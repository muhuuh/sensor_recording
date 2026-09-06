"""Preparation operations appended to rig_remote_control.py over SSH."""

def network_state():
    def get(field):
        p = subprocess.run(['nmcli','-g',field,'device','show','wlan0'],capture_output=True,text=True,timeout=10)
        if p.returncode:
            raise RuntimeError('Cannot inspect Pi wlan0: ' + p.stderr.strip())
        return p.stdout.strip().replace('\\:', ':')
    connection = get('GENERAL.CONNECTION')
    connection_uuid = get('GENERAL.CON-UUID')
    mac = get('GENERAL.HWADDR')
    addresses = [x.split('/')[0] for x in get('IP4.ADDRESS').splitlines() if x]
    ssid = ''
    if connection_uuid and connection_uuid != '--':
        p = subprocess.run(['nmcli','-g','802-11-wireless.ssid','connection','show','uuid',connection_uuid],capture_output=True,text=True,timeout=10)
        if p.returncode == 0:
            ssid = p.stdout.strip()
    idle_error = None
    try:
        require_idle()
    except RuntimeError as e:
        idle_error = str(e)
    return dict(connection=connection, uuid=connection_uuid, ssid=ssid, mac=mac,
                ipv4=addresses, idle=idle_error is None, idle_error=idle_error)


def prepare_operation(request):
    action = request['action']
    if action == 'network':
        return network_state()
    if action == 'join-hotspot':
        CONTROL.mkdir(parents=True, exist_ok=True)
        with (CONTROL/'operation.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            require_idle()
            current = network_state()
            if current['ssid'] == 'CookingRig':
                return {'unchanged':True, 'rollback_unit':None}
            def checked(args):
                p = subprocess.run(args,capture_output=True,text=True,timeout=20)
                if p.returncode:
                    raise RuntimeError('Saved-hotspot switch failed: '+p.stderr.strip())
                return p.stdout.strip()
            profile='CookingRig-laptop'
            ssid=checked(['nmcli','-g','802-11-wireless.ssid','connection','show',profile])
            if ssid != 'CookingRig':
                raise RuntimeError('Expected saved CookingRig profile; do not recreate credentials automatically.')
            target=checked(['nmcli','-g','connection.uuid','connection','show',profile])
            fallback=current['uuid']
            if not re.fullmatch(r'[0-9a-f-]{36}',target) or not re.fullmatch(r'[0-9a-f-]{36}',fallback):
                raise RuntimeError('Cannot establish saved-profile rollback; inspect networking first.')
            scan=checked(['nmcli','-t','-f','SSID','device','wifi','list','ifname','wlan0','--rescan','yes'])
            if 'CookingRig' not in scan.splitlines():
                raise RuntimeError('Pi does not see CookingRig; current connection retained.')
            unit='cooking-rig-prep-'+uuid.uuid4().hex[:12]
            checked(['sudo','-n','systemd-run','--unit='+unit+'-rollback','--on-active=90s',
                     '/usr/bin/nmcli','connection','up','uuid',fallback])
            checked(['sudo','-n','systemd-run','--unit='+unit+'-switch','--on-active=3s',
                     '/usr/bin/nmcli','connection','up','uuid',target])
            return {'rollback_unit':unit+'-rollback', 'rollback_seconds':90, 'target_uuid':target}
    if action == 'confirm-hotspot':
        state=network_state()
        if state['ssid'] != 'CookingRig':
            raise RuntimeError('Pi is not connected to CookingRig; recovery timer retained.')
        unit=request.get('rollback_unit')
        if unit:
            if not re.fullmatch(r'cooking-rig-prep-[0-9a-f]{12}-rollback',unit):
                raise ValueError('Unexpected recovery timer name')
            subprocess.run(['sudo','-n','systemctl','stop',unit+'.timer'],check=True,timeout=10,capture_output=True)
        return state
    if action == 'validate':
        path=run_dir(request)
        state=json.loads((path/'run.json').read_text())
        if state['seconds'] != 30 or state['snapshot_interval_s'] != 10:
            raise RuntimeError('Preparation needs its exact 30-second, 10-second-snapshot test.')
        if '--enable_usb_audio' not in state.get('command', []):
            raise RuntimeError('Preparation run did not include the required RODE USB microphone.')
        session=completed(path)
        out=path/'preparation_validation'
        args=[str(PYTHON),'-','--session-dir',str(session),'--out-dir',str(out),'--preparation']
        p=subprocess.run(args,input=request['checker_source'].encode('utf-8'),capture_output=True,timeout=90)
        try:
            report=json.loads(p.stdout)
        except (ValueError,UnicodeDecodeError):
            raise RuntimeError('Pi validation did not return a report: '+p.stderr.decode(errors='replace')[-1200:])
        return dict(run_id=path.name,session=str(session),validator_exit=p.returncode,report=report)
    raise ValueError('Unknown preparation operation')
