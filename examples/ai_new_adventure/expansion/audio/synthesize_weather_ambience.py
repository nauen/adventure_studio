"""Original repeatable game ambiance: rain on observatory stone and distant thunder."""
import numpy as np
from pathlib import Path
import wave
import subprocess
RATE=22050
DURATION=42
rng=np.random.default_rng(1081)
n=RATE*DURATION
t=np.arange(n)/RATE
freq=np.fft.rfftfreq(n,1/RATE)
def shaped(lo,hi):
    spec=np.fft.rfft(rng.normal(size=n))
    shape=(freq/lo)**2/(1+(freq/lo)**2)
    shape/=np.sqrt(1+(freq/hi)**4)
    signal=np.fft.irfft(spec*shape,n)
    return signal/(signal.std()+1e-12)
# Stationary cyclic noise bed and slow gust modulation, exact periodic boundaries.
rain=shaped(380,5500)*(.62+.16*np.sin(2*np.pi*t/DURATION)+.12*np.sin(4*np.pi*t/DURATION+.9))
wind=shaped(45,430)*(.28+.09*np.cos(6*np.pi*t/DURATION+1.4))
rumble=shaped(24,120)
out=.063*rain+.055*wind
for start,amount in ((7.3,.16),(23.1,.20),(34.5,.13)):
    delta=(t-start)%DURATION
    env=(1-np.exp(-delta/.34))*np.exp(-delta/2.1)
    out+=amount*rumble*env
# Short individual drops against metal, softened by wet stone.
for start in rng.integers(0,n,820):
    length=int(rng.uniform(.016,.040)*RATE)
    d=np.arange(length)/RATE
    hit=np.sin(2*np.pi*rng.uniform(880,2350)*d)*np.exp(-d/rng.uniform(.004,.012))
    out[(start+np.arange(length))%n]+=rng.uniform(.016,.055)*hit
out=np.tanh(out*1.25)*.80
p=Path(__file__).parent
with wave.open(str(p/"weather-deck-ambience.wav"),"wb") as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE)
    w.writeframes((out*32767).astype("<i2").tobytes())
# SCUMM V6 room waveform review and native export use the classic VOC 1.10
# single PCM block. FFmpeg's VOC muxer writes a newer, multi-block header;
# keep the very same unsigned PCM samples in the supported native container.
samples=subprocess.check_output(["ffmpeg","-v","error","-i",str(p/"weather-deck-ambience.wav"),
                                "-ar",str(RATE),"-ac","1","-c:a","pcm_u8","-f","u8","-"])
version=0x010a
header=b"Creative Voice File\x1a"+(26).to_bytes(2,"little")+version.to_bytes(2,"little")+((~version+0x1234)&0xffff).to_bytes(2,"little")
time_constant=256-round(1_000_000/RATE)
(p/"weather-deck-ambience.voc").write_bytes(header+b"\x01"+(len(samples)+2).to_bytes(3,"little")+bytes((time_constant,0))+samples+b"\x00")
print("duration",DURATION,"RMS",round(float(np.sqrt(np.mean(out**2))),4),"peak",round(float(np.max(abs(out))),4))
