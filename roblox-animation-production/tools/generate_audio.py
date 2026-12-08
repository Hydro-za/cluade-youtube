"""Generate original, royalty-free-style placeholder WAV effects using only Python stdlib.
Run: python tools/generate_audio.py
These are synthesized from scratch; they are not recordings or licensed music.
"""
import math, random, wave, struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output"/"audio"
OUT.mkdir(parents=True,exist_ok=True)
RATE=44100
random.seed(27)

def write_wav(name, samples):
    peak=max(1e-9,max(abs(x) for x in samples))
    with wave.open(str(OUT/name),"wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h",int(max(-1,min(1,x/peak*.88))*32767)) for x in samples))

def envelope(t,d,attack=.01,release=.08):
    return min(1,t/max(attack,1e-5),max(0,(d-t)/max(release,1e-5)))

def tone(freq,d,decay=3,slide=0):
    n=int(RATE*d); out=[]
    for i in range(n):
        t=i/RATE; f=freq+slide*t
        out.append(math.sin(2*math.pi*f*t)*math.exp(-decay*t)*envelope(t,d,.005,.04))
    return out

def noise_burst(d,low_decay=8):
    n=int(RATE*d); out=[]; prev=0
    for i in range(n):
        t=i/RATE; raw=random.uniform(-1,1); prev=.72*prev+.28*raw
        out.append(prev*math.exp(-low_decay*t)*envelope(t,d,.002,.09))
    return out

def whoosh(d=.55):
    n=int(RATE*d); out=[]
    for i in range(n):
        t=i/RATE; sweep=math.sin(math.pi*t/d)**2
        out.append(random.uniform(-1,1)*sweep*.55 + math.sin(2*math.pi*(180+900*t/d)*t)*sweep*.22)
    return out

def ambience(d=8):
    n=int(RATE*d); out=[]; phase=0
    for i in range(n):
        t=i/RATE; phase+=2*math.pi*(110+2*math.sin(t*.7))/RATE
        out.append(.12*math.sin(phase)+.045*math.sin(phase*1.51)+random.uniform(-.025,.025))
    return out

def main():
    write_wav("sfx_whoosh.wav",whoosh())
    write_wav("sfx_pop.wav",tone(620,.18,9,420))
    write_wav("sfx_impact.wav",[a+b for a,b in zip(noise_burst(.42,12),tone(72,.42,7,-30))])
    write_wav("sfx_success.wav",tone(660,.18,3)+tone(880,.24,3))
    write_wav("sfx_surprise.wav",tone(240,.35,2,650))
    write_wav("sfx_footstep.wav",noise_burst(.12,22))
    write_wav("ambience_soft_pulse.wav",ambience(8))
    print("Generated original WAV files in",OUT)

if __name__=="__main__": main()
