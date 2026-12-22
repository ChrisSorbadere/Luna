#!/bin/bash
# Essais de Luna sur émulateur : mise à jour par-dessus, réglages gardés, position, Retour, alertes, redémarrage, hors ligne.
set -x
P=io.github.chrissorbadere.luna; O=/tmp/essais; mkdir -p $O; : > $O/tests.txt; D=$(dirname "$0")
voir() { adb exec-out screencap -p > $O/$1.png; }
js() { python3 $D/android_js.py "$1"; }
verif() { if [ "$2" = "$3" ]; then echo "ok     $1" >> $O/tests.txt; else echo "ECHEC  $1 : « $2 » au lieu de « $3 »" >> $O/tests.txt; fi; }
ouvrir() { adb shell am start -W -n $P/.MainActivity >/dev/null; sleep ${1:-10}; }
droits() { for p in POST_NOTIFICATIONS ACCESS_FINE_LOCATION ACCESS_COARSE_LOCATION; do adb shell pm grant $P android.permission.$p; done; }
adb shell settings put global stay_on_while_plugged_in 3; adb shell settings put global auto_time_zone 0; adb shell cmd alarm set-timezone Europe/Madrid
adb shell settings put secure location_mode 3; adb emu geo fix -0.8891 41.6488
if [ "$ESSAI" = maj ]; then      # l'APK du téléphone se met-il à jour tout seul, sans réinstallation ?
  adb install /tmp/publie.apk; droits; ouvrir 45; voir maj1; adb shell am force-stop $P; ouvrir 45; voir maj2; adb shell am force-stop $P; ouvrir 15; voir maj3
  adb shell uiautomator dump /sdcard/v.xml; adb pull /sdcard/v.xml $O/v.xml; adb logcat -d | grep -iE "LiveUpdate|chromium.*(Uncaught|Error)|FATAL" | tail -60 > $O/logcat.txt; exit 0
fi
# 1. APK du téléphone, puis nouvelle version signée par-dessus
adb install /tmp/publie.apk; droits; ouvrir 12; voir 1-publie; adb install -r /tmp/nouveau.apk | tee $O/maj.txt; ouvrir 14; voir 2-nouveau
verif "installation par-dessus la version du téléphone" "$(grep -c Success $O/maj.txt)" 1; adb uninstall $P
# 2. mêmes versions en mode essai : contenu vérifié
adb install /tmp/ancien-debug.apk; droits; ouvrir 14
js "(()=>{state.settings.red=false;state.settings.text='xl';state.settings.zodiac=true;state.settings.alerts.new=true;saveSettings();setLocation(44.8378,-0.5792,'Bordeaux','manual');return APP_VERSION})()" | tee $O/ancien.txt; sleep 4; adb shell am force-stop $P
adb install -r /tmp/nouveau-debug.apk; ouvrir 16
verif "réglages et lieu gardés" "$(js "[APP_VERSION>='10',state.settings.text,state.settings.zodiac,state.settings.alerts.new,state.loc.name,state.loc.mode].join()")" '"true,xl,true,true,Bordeaux,manual"'
verif "polices embarquées" "$(js "document.fonts.check('600 16px \"Fira Sans\"')")" true
js "JSON.stringify({meteo:wx.ts&&wx.data.timezone,echec:wx.failed,lancements:(spx.data||[]).map(l=>[l.name,l.net,l.prec,l.status]),tle:iss.tle&&iss.tle.l1,passages:iss.passes&&iss.passes.map(p=>fmtDay(p.start)+' '+fmtTime(p.start)+' '+Math.round(p.max)),agent:navigator.userAgent})" > $O/services.txt
voir 3-accueil; js "ACT.homego(0)"; sleep 2; voir 4-soir; js "goTab(1)"; sleep 2; voir 5-ciel; js "ACT.red()"; sleep 1; voir 6-ciel-rouge
# 3. bouton Retour
js "openSheet('settings')"; sleep 1; voir 7-reglages-rouge; adb shell input keyevent BACK; sleep 1; verif "Retour ferme la fenêtre" "$(js "document.querySelectorAll('.sheet').length")" 0
adb shell input keyevent BACK; sleep 1; verif "Retour ramène à Ce soir" "$(js "state.tab")" 0
adb shell input keyevent BACK; sleep 3; verif "Retour quitte" "$(adb shell dumpsys activity activities | grep -m1 topResumed | grep -c $P)" 0
# 4. position du téléphone et voyage, appli gardée en mémoire
ouvrir 12; adb emu geo fix -0.8891 41.6488; js "geolocate(true)"; sleep 8; js "JSON.stringify(state.loc)" > $O/position.txt; verif "position trouvée" "$(js "state.loc.mode+Math.round(state.loc.lat)")" '"gps42"'
adb shell input keyevent HOME; sleep 2; adb shell cmd alarm set-timezone America/Martinique; js "_posTs=0" >/dev/null
# « geo fix » ne déplace pas toujours l'émulateur une seconde fois : positions fournies par Android lui-même
adb shell appops set com.android.shell android:mock_location allow
for f in gps network fused; do adb shell cmd location providers add-test-provider $f; adb shell cmd location providers set-test-provider-enabled $f true; done
( for i in $(seq 1 60); do for f in gps network fused; do adb shell cmd location providers set-test-provider-location $f --location 14.6037,-61.067 --accuracy 10; done; sleep 1; done ) >/dev/null 2>&1 &
sleep 50   # plus de 30 s d'absence : la position d'avant le départ ne doit plus servir
ouvrir 10; js "getPos({enableHighAccuracy:true,timeout:25000,maximumAge:0}).then(p=>'GPS brut '+p.coords.latitude+' '+new Date(p.timestamp).toISOString(),e=>'GPS erreur '+e.code)" >> $O/position.txt; sleep 30
js "JSON.stringify([state.loc,fmtTime(new Date()),Math.round((Date.now()-_posTs)/1000),_geoBusy])" >> $O/position.txt; verif "lieu à jour en Martinique au retour" "$(js "Math.round(state.loc.lat)")" 15; voir 8-martinique
# 5. alertes, puis redémarrage du téléphone
js "(async()=>{await scheduleNative();const n=(await LN.getPending()).notifications;return JSON.stringify(n.map(x=>x.title+' | '+x.body))})()" | tee $O/alertes.txt; N=$(js "LN.getPending().then(r=>r.notifications.length)")
verif "alertes programmées" "$([ "$N" -gt 3 ] && echo oui)" oui
adb shell dumpsys alarm | grep -A4 "$P" | grep -oE "origWhen=[0-9: .-]+" | sort -u > $O/alarmes.txt
adb shell am kill $P; adb reboot; adb wait-for-device; until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done; adb shell input keyevent 82
for i in $(seq 1 30); do M=$(adb shell dumpsys alarm | grep -cE "RTC_WAKEUP.*$P"); [ "$M" -gt 2 ] && break; sleep 8; done; verif "alertes reprogrammées après redémarrage, sans ouvrir Luna" "$([ "$M" -gt 2 ] && echo oui)" oui
# 6. sans réseau
adb shell svc wifi disable; adb shell svc data disable; sleep 4; ouvrir 14; verif "démarre hors ligne et le dit" "$(js "document.querySelectorAll('.hero').length+' '+document.getElementById('hmst').innerText.split('\\n')[0]")" '"1 Hors ligne"'; js "ACT.homego(0)"; sleep 2; voir 9-hors-ligne
adb logcat -d | grep -iE "Luna|chromium.*(Uncaught|Error)|AndroidRuntime|FATAL" | tail -60 > $O/logcat.txt; verif "aucun plantage" "$(adb logcat -d | grep -cE "FATAL EXCEPTION|Uncaught .*(Reference|Type|Range)Error")" 0
cat $O/tests.txt; while IFS= read -r l; do echo "::notice::$l"; done < $O/tests.txt
! grep -q ECHEC $O/tests.txt
