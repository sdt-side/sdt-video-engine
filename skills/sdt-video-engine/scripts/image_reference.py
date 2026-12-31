"""Content-based screening of common still-image containers (stdlib only).

This is not a pixel decoder or visual validation. Reject unsupported/malformed
containers instead of passing arbitrary files as images.
"""
import struct
import zlib

def image_kind(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        pos=8; header=False; image=False
        while pos+12<=len(data):
            n=int.from_bytes(data[pos:pos+4],"big")
            end=pos+12+n
            if end>len(data): return None
            kind=data[pos+4:pos+8]; body=data[pos+8:end-4]
            if zlib.crc32(kind+body)&0xffffffff != int.from_bytes(data[end-4:end],"big"): return None
            if not header:
                if kind!=b"IHDR" or n!=13 or not all(struct.unpack(">II",body[:8])): return None
                header=True
            if kind==b"IDAT" and n: image=True
            if kind==b"IEND": return "PNG" if image and n==0 and end==len(data) else None
            pos=end
        return None
    if data.startswith(b"\xff\xd8"):
        pos=2; dimensions=False
        sof={0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}
        while pos+1<len(data):
            if data[pos]!=0xff: return None
            while pos<len(data) and data[pos]==0xff: pos+=1
            if pos>=len(data): return None
            marker=data[pos]; pos+=1
            if marker==0xd9: return None
            if marker==0x01 or 0xd0<=marker<=0xd7: continue
            if pos+2>len(data): return None
            n=int.from_bytes(data[pos:pos+2],"big"); end=pos+n
            if n<2 or end>len(data): return None
            if marker in sof:
                dimensions=n>=8 and all(struct.unpack(">HH",data[pos+3:pos+7]))
            if marker==0xda:
                return "JPEG" if dimensions and data.rfind(b"\xff\xd9",end)>end else None
            pos=end
        return None
    if data[:6] in (b"GIF87a",b"GIF89a"):
        if len(data)<14 or not all(struct.unpack("<HH",data[6:10])): return None
        pos=13
        if data[10]&0x80: pos+=3*(2**((data[10]&7)+1))
        seen=False
        while pos<len(data):
            marker=data[pos]; pos+=1
            if marker==0x3b: return "GIF" if seen and pos==len(data) else None
            if marker==0x2c:
                if pos+9>len(data) or not all(struct.unpack("<HH",data[pos+4:pos+8])): return None
                packed=data[pos+8]; pos+=9
                if packed&0x80: pos+=3*(2**((packed&7)+1))
                if pos>=len(data) or not 2<=data[pos]<=8: return None
                pos+=1; seen=True
            elif marker==0x21:
                if pos>=len(data): return None
                pos+=1
            else: return None
            while pos<len(data):
                n=data[pos]; pos+=1
                if n==0: break
                pos+=n
                if pos>len(data): return None
            else: return None
        return None
    if data[:4]==b"RIFF" and data[8:12]==b"WEBP":
        if len(data)<20 or int.from_bytes(data[4:8],"little")+8!=len(data): return None
        pos=12; seen=False
        while pos+8<=len(data):
            kind=data[pos:pos+4]; n=int.from_bytes(data[pos+4:pos+8],"little")
            start=pos+8; end=start+n
            if end+(n&1)>len(data): return None
            body=data[start:end]
            if kind==b"VP8 " and n>=10 and body[3:6]==b"\x9d\x01\x2a": seen=True
            if kind==b"VP8L" and n>=5 and body[0]==0x2f: seen=True
            if kind==b"ANMF" and n>=24: seen=True
            pos=end+(n&1)
        return "WebP" if seen and pos==len(data) else None
    return None
