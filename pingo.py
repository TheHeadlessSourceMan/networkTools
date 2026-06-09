"""
Interface to ping
"""
import typing
import os
import subprocess


def pingo(address:str)->typing.Tuple[str,str,float,float,float]:
    """
    Interface to ping
    """
    ip=None
    dataLoss=0.0
    times=[]
    if os.name=='nt':
        # because why would microsquash be standard?
        numCountFlag='-n'
        packetSizeFlag='-l'
    else:
        numCountFlag='-c'
        packetSizeFlag='-s'
    cmd=['ping',numCountFlag,'10',packetSizeFlag,'1472',address]
    #print(' '.join(cmd))
    po=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    out,_=po.communicate()
    lines=out.decode('utf-8',errors='ignore').strip()\
        .replace('\r','').split('\n')
    state=0
    for line in lines:
        if state==0:
            if line.startswith('From ') or line.startswith('Pinging '):
                state=1
        elif state==1:
            line=line.strip()
            if line:
                stuff=line.split(':')
                if ip is None:
                    ip=stuff[0].rsplit(maxsplit=2)[-1]\
                        .replace('(','').replace(')','')
                s=stuff[1].split('time',1)[-1].split('=',1)[-1]\
                    .strip().replace('ms',' ').split(maxsplit=1)[0]
                times.append(float(s))
            else:
                state=2
        elif state==2:
            line=line.strip()
            if line.startswith('---') or line.startswith('Ping statistics '):
                continue
            else:
                s=line.rsplit('%',1)[0].replace('(',' ').rsplit(maxsplit=1)[-1]
                dataLoss=float(s)/100.0
                break
    ms=sum(times)/len(times)
    mbps=24/ms
    if ip is None:
        ip='unknown'
    return (address,ip,ms,mbps,dataLoss)


def fixedtable(
    header:typing.Iterable[str],
    datarows:typing.Iterable[typing.Iterable[typing.Any]],
    sep:str='='):
    """
    Util to create a fixed-width table.

    :param header: table header labels
    :param datarows: list of lists
    :param sep: separator character (can be "" for no
        separation between header and data)
    """
    widths=[len(h) for h in header]
    datarows=[[str(col) for col in row] for row in datarows]
    for row in datarows:
        widths=[max(len(a),b) for a,b in zip(row,widths)]
    ret=[]
    cc=[]
    for w,col in zip(widths,row):
        cc.append(col)
        cc.append(' '*(w-len(col)))
    ret.append(' '.join(cc))
    if sep:
        cc=[]
        for w,col in zip(widths,row):
            cc.append(col)
            cc.append(sep*(w-len(col)))
        ret.append(' '.join(cc))
    for row in datarows:
        cc=[]
        for w,col in zip(widths,row):
            cc.append(col)
            cc.append(' '*(w-len(col)))
        ret.append(' '.join(cc))
    return '\n'.join(ret)


if __name__=='__main__':
    import sys
    ret=pingo(sys.argv[1])
    print(fixedtable(("address","ip","ms","mbps","loss"),(ret,)))
