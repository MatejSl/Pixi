function send(cmd) {
    fetch('/cmd/' + cmd)
        .then(r => r.json())
        .then(d => {

            if (d.direction !== undefined)
                document.getElementById('direction').innerText = d.direction + '°';
            if (d.power !== undefined)
                document.getElementById('power').innerText = d.power + '%';
            if (d.cam_pan !== undefined)
                document.getElementById('pan').innerText = d.cam_pan + '°';
            if (d.cam_tilt !== undefined)
                document.getElementById('tilt').innerText = d.cam_tilt + '°';

            const status = document.getElementById('status');
            status.innerText = '[ STATUS: CONNECTED ]';
            status.className = 'connected';
        })
        .catch(err => {
            const status = document.getElementById('status');
            status.innerText = '[ STATUS: DISCONNECTED ]';
            status.className = 'disconnected';
            console.error('Chyba spojenia:', err);
        });
}