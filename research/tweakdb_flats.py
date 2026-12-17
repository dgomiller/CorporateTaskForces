"""Offline TweakDB flat reader (see memory reference-tweakdb-flat-reader). Usage: flats.py tweakdb_ep1.bin"""
import sys,struct,zlib
B=open(sys.argv[1],'rb').read()
def fnv(s):
    h=0xcbf29ce484222325
    for c in s.encode(): h=((h^c)*0x100000001b3)&0xFFFFFFFFFFFFFFFF
    return h
def tid(name): return zlib.crc32(name.encode())|(len(name)<<32)
ntypes=struct.unpack_from('<I',B,0x20)[0]
types={}
for i in range(ntypes):
    h,vc,kc=struct.unpack_from('<QII',B,0x24+i*16); types[h]=(vc,kc)
def block(typename, probe_name, valsize):
    """Return {tdbid: value_bytes} for one flat type, located via a key known to exist."""
    vc,kc=types[fnv(typename)]
    pat=struct.pack('<IB',zlib.crc32(probe_name.encode()),len(probe_name))+b'\0\0\0'
    i=B.find(pat)
    assert i>=0, probe_name
    # walk back to the start of the keys array (12-byte entries)
    j=i
    while True:
        k=j-12
        cnt=struct.unpack_from('<I',B,k-4+12)[0] if False else None
        if B[k+5:k+8]!=b'\0\0\0' or struct.unpack_from('<I',B,k+8)[0]>=vc: break
        j=k
    # j = first key; the u32 before it is the key count
    assert struct.unpack_from('<I',B,j-4)[0]==kc, (struct.unpack_from('<I',B,j-4)[0],kc)
    vstart=j-4-vc*valsize
    out={}
    for n in range(kc):
        o=j+n*12; key=struct.unpack_from('<Q',B,o)[0]&0xFFFFFFFFFF; vi=struct.unpack_from('<I',B,o+8)[0]
        out[key]=B[vstart+vi*valsize:vstart+(vi+1)*valsize]
    return out

def block_any(probe_name, valsize):
    """Like block(), but needs no type name: value count = 1 + highest index, checked against the u32 before the values."""
    pat=struct.pack('<IB',zlib.crc32(probe_name.encode()),len(probe_name))+b'\0\0\0'
    i=B.find(pat); assert i>=0, probe_name
    j=i
    while B[j-12+5:j-12+8]==b'\0\0\0' and struct.unpack_from('<I',B,j-12+8)[0]<10_000_000: j-=12
    kc=struct.unpack_from('<I',B,j-4)[0]
    idx=[struct.unpack_from('<I',B,j+n*12+8)[0] for n in range(kc)]
    vc=max(idx)+1
    vstart=j-4-vc*valsize
    assert struct.unpack_from('<I',B,vstart-4)[0]==vc, ('value count mismatch', struct.unpack_from('<I',B,vstart-4)[0], vc)
    return {struct.unpack_from('<Q',B,j+n*12)[0]&0xFFFFFFFFFF: B[vstart+idx[n]*valsize:vstart+(idx[n]+1)*valsize] for n in range(kc)}
