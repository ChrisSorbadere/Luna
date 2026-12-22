"""Exécute du JavaScript dans Luna sur l'émulateur (APK en mode essai) : python3 android_js.py 'expression'"""
import subprocess, sys, json, re, time, urllib.request, websocket
P = 'io.github.chrissorbadere.luna'
def js(code, essais=12):
    for _ in range(essais):
        try:
            pid = subprocess.run(['adb', 'shell', 'pidof', P], capture_output=True, text=True).stdout.split()[0]
            subprocess.run(['adb', 'forward', 'tcp:9222', f'localabstract:webview_devtools_remote_{pid}'], check=True, capture_output=True)
            pg = [x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=5)) if x['type'] == 'page'][0]
            w = websocket.create_connection(pg['webSocketDebuggerUrl'], timeout=60, suppress_origin=True)
            w.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'awaitPromise': True, 'returnByValue': True}}))
            while True:
                m = json.loads(w.recv())
                if m.get('id') == 1: w.close(); r = m['result']; return r['result'].get('value') if 'exceptionDetails' not in r else 'ERREUR ' + json.dumps(r['exceptionDetails'])[:400]
        except Exception as e: err = e; time.sleep(3)
    return f'INJOIGNABLE {err}'
if __name__ == '__main__': print(json.dumps(js(sys.argv[1]), ensure_ascii=False))
