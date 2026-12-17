import sys,os,shutil,zipfile,re,subprocess
src,neg,py=sys.argv[1:4]; O=os.path.join(neg,"06_Order_Ready")
def run(name,fn):
    shutil.rmtree(O,ignore_errors=True); shutil.copytree(os.path.join(src,"06_Order_Ready"),O); fn()
    r=subprocess.run([py,os.path.join(neg,"01_Final_Project","tools","verify_output.py")],capture_output=True,text=True,encoding="utf8")
    print(name,"-> Code",r.returncode,"|",r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr[-300:])
def ged(n,f):
    p=os.path.join(O,"Gerber.zip"); z=zipfile.ZipFile(p); d={x:z.read(x).decode() for x in z.namelist()}; z.close(); k=[x for x in d if x.endswith(n)][0]; o=d[k]; d[k]=f(o); assert o!=d[k],"Testdatei unveraendert"
    with zipfile.ZipFile(p,"w") as z: [z.writestr(a,b) for a,b in d.items()]
def txt(n,f):
    p=os.path.join(O,n); t=open(p,encoding="utf8").read(); u=f(t); assert t!=u; open(p,"w",encoding="utf8").write(u)
def short(t):
    a=re.search(r"%ADD(\d+)C,0\.600000\*%",t)[1]; return t.replace("M02*",f"D{a}*\nX2000000Y42000000D02*\nX2000000Y39460000D01*\nM02*")


L=r"(?m)^X-?[\d.]+Y-?[\d.]+\r?\n"
run("Bohrdatei: eine Via-Bohrung fehlt",lambda:ged("PTH.drl",lambda t:re.sub(L,"",t,count=1)))
def tht(t):
    m=list(re.finditer(L,t))[-1]; return t[:m.start()]+t[m.end():]
run("Bohrdatei: eine THT-Bohrung fehlt",lambda:ged("PTH.drl",tht))
def line(x1,y1,x2,y2,w="0.200000"):
    def f(t, y1=52-y1, y2=52-y2):      # Platinenkoordinaten (y nach unten) -> Gerber
        return t.replace("M02*",f"%LPD*%\n%ADD99C,{w}*%\nD99*\nG01*\nX{int(x1*1e6)}Y{int(y1*1e6)}D02*\nX{int(x2*1e6)}Y{int(y2*1e6)}D01*\nM02*")
    return f
def swap():
    p=os.path.join(O,"Gerber.zip"); z=zipfile.ZipFile(p); d={x:z.read(x) for x in z.namelist()}; z.close(); a=[x for x in d if x.endswith("In1_Cu.g1")][0]; b=[x for x in d if x.endswith("In2_Cu.g2")][0]; d[a],d[b]=d[b],d[a]
    with zipfile.ZipFile(p,"w") as z: [z.writestr(k,v) for k,v in d.items()]
def drop():
    p=os.path.join(O,"Gerber.zip"); z=zipfile.ZipFile(p); d={x:z.read(x) for x in z.namelist()}; z.close(); d={k:v for k,v in d.items() if not k.endswith("In2_Cu.g2")}
    with zipfile.ZipFile(p,"w") as z: [z.writestr(k,v) for k,v in d.items()]
run("In1 und In2 vertauscht",swap)
run("In2 fehlt im ZIP",drop)
run("In2: Steg verbindet +3V3 mit A3V3",lambda:ged("In2_Cu.g2",line(20,35,25,35)))
run("In1: Masse in zwei Teile getrennt",lambda:ged("In1_Cu.g1",lambda t:line(0,26,41,26)(t).replace("%LPD*%\n%ADD99","%LPC*%\n%ADD99")))
run("In1: Signal-Via an Masse (TX bei 12.5/20.0)",lambda:ged("In1_Cu.g1",line(12.5,20.0,12.5,21.5)))
run("Oben: Kurzschluss zweier Codec-Pins (Pin 1-2)",lambda:ged("F_Cu.gtl",line(6.7,31.2,6.7,31.6)))
run("Unten: JP_TX gebrueckt",lambda:ged("B_Cu.gbl",line(17.3,11.0,18.7,11.0)))
run("CPL: U4 um 90 Grad gedreht",lambda:txt("CPL.csv",lambda t:re.sub(r"(?m)^(\"?U4\"?,.*?)(\d+)(\.0+)?(\"?)\s*$",lambda m:m[1]+str((int(m[2])+90)%360)+m[4],t)))
run("CPL: D6 um 180 Grad gedreht",lambda:txt("CPL.csv",lambda t:re.sub(r"(?m)^(\"?D6\"?,.*?)(\d+)(\.0+)?(\"?)\s*$",lambda m:m[1]+str((int(m[2])+180)%360)+m[4],t)))
run("BOM: U5 falsche LCSC-Nummer",lambda:txt("BOM.csv",lambda t:t.replace("C50282","C50283")))
run("CPL: Buchse JL1 um einen Pin versetzt",lambda:txt("CPL.csv",lambda t:re.sub(r"(?m)^(JL1,[^,]*,)([\d.]+)mm",lambda m:m[1]+f"{float(m[2])-2.54:.3f}mm",t)))
run("CPL: Buchse JR2 fehlt",lambda:txt("CPL.csv",lambda t:re.sub(r"(?m)^JR2,.*\r?\n","",t)))
run("unveraendert",lambda:None)
