import sys,os,json,base64,time;sys.path.insert(0,"essai")
import apercu,partage,logging;logging.basicConfig();print(apercu.navigateur())
C="PANNEAU1-eyJzdHlsZSI6InBlcnNvIiwiY291bGV1ciI6IiIsIm9yZHJlIjpbImNoYWxldXIiLCJzb24iLCJtdXNpcXVlIiwiYXBwbGlzIiwibW9udGV1ciIsInRhY2hlcyIsInNhbnRlIiwibWljcm8iLCJlbnZvaSIsInBhcnRpZXMiLCJwb2ludGV1ciIsIm9icyIsImFycmV0Il0sImNhY2hlcyI6eyJtb250ZXVyIjp0cnVlLCJtaWNybyI6dHJ1ZSwiYXJyZXQiOnRydWV9LCJkZW1pIjp7ImNoYWxldXIiOnRydWUsImFwcGxpcyI6dHJ1ZSwidGFjaGVzIjp0cnVlLCJtaWNybyI6dHJ1ZSwiZW52b2kiOnRydWUsInBhcnRpZXMiOnRydWUsInBvaW50ZXVyIjp0cnVlLCJvYnMiOnRydWUsImFycmV0Ijp0cnVlfSwicGVyc28iOnsiZm9uZCI6IiMwMDAwMDAiLCJjYXJ0ZSI6IiMwMDU5NTciLCJ0ZXh0ZSI6IiNlZWYwZjYiLCJhY2NlbnQiOiIjZWVmMGY2Iiwicm9uZCI6MjIsInRhaWxsZSI6NjcsImxldHRyZXMiOiJjb2RlIiwiY2hpZmZyZXMiOiJjcmFpZSIsImVmZmV0IjoiYXVjdW4ifSwiamV1IjpbXSwiZm9uZCI6eyJpbWFnZSI6Im9jZWFuIiwidm9pbGUiOjAsImZsb3UiOjAsImJsb2NzIjozM319"
s=partage.lire_style(C);t=time.time()
open("ap1.png","wb").write(apercu.faire({"titre":"Style app","sous":"Fond Océan","couleurs":s["couleurs"],"fond":s["fond_id"],"style":partage.ouvrir("PANNEAU1-",C)}));print(time.time()-t)
w=json.load(open("panneau/web/bibliotheque.json"))[5]["widget"]
open("ap2.png","wb").write(apercu.faire({"titre":w["nom"],"sous":"4 boutons","couleurs":["#171a24",w["couleur"],"#eef0f6",w["couleur"]],"widget":w}))
print(len(C),len(s["code"]));a=s["code"]
json.dump([C,a],open("codes.json","w"))
for i,x in enumerate(({"style":"retro"},{"style":"neon","fond":{"image":"aurore"}},{"style":"clair","couleur":"Rose"})):
    z=partage.lire_style(partage.ecrire("PANNEAU1-",x));open(f"/tmp/t/ap{i+3}.png","wb").write(apercu.faire({"titre":"Mon bureau du dimanche soir","sous":z["nom"],"couleurs":z["couleurs"],"fond":z["fond_id"],"style":x}))
