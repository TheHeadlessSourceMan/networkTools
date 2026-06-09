"""
network tools for managing vpn connection
"""
import typing
import subprocess


def getNetworkAdapters()->typing.List[typing.Dict[str,str]]:
    """
    On windows list all network adapters and their current state
    """
    ret=[]
    cmd=['powershell','-c','Get-NetAdapter']
    po=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    out,_=po.communicate()
    adapters=out.decode('utf-8',errors='ignore').strip().split('\n')
    headers=adapters[0].split()
    sizes=[26,40,8,13,18,1000]
    for line in adapters[2:]:
        lineLen=len(line)-1
        adapter={}
        lastIdx=0
        for size,colNo in enumerate(sizes):
            idx=min(lastIdx+size,lineLen)
            try:
                adapter[headers[colNo]]=line[lastIdx:idx].strip()
            except IndexError:
                print('\n'.join(adapters))
                print(len(line),lastIdx,idx)
                print(len(headers),colNo)
                if colNo<len(headers):
                    print(len(adapter),headers[colNo])
            lastIdx=idx
        ret.append(adapter)
    return ret

def isVpnConnected():
    """
    Determine whether Cisco vpn is connected
    """
    oldWay=False
    if oldWay:
        for adapter in getNetworkAdapters():
            if adapter['InterfaceDescription'].startswith("Cisco AnyConnect "):
                status=adapter.get('St')
                if status is None:
                    status=adapter.get('Status')
                return status=='Up'
    else:
        # instead of mucking around with parsing the results,
        # get powershell to do the munging
        cmd=['powershell','-c',
            '(Get-NetAdapter | Where-Object {$_.InterfaceDescription -like "Cisco AnyConnect*"}).Status']  # noqa: E501 # pylint: disable=line-too-long
        po=subprocess.Popen(cmd,stdout=subprocess.PIPE)
        out,_=po.communicate()
        status=out.decode('utf-8',errors='ignore').strip()
        if status:
            return status=='Up'
    raise Exception('No "Cisco AnyConnect" adapter found')

def openVpnDialog():
    """
    Does just what it says
    """
    ui=r"C:\Program Files (x86)\Cisco\Cisco AnyConnect Secure Mobility Client\vpnui.exe"  # noqa: E501 # pylint: disable=line-too-long
    DETACHED_PROCESS=0x00000008
    creationflags=DETACHED_PROCESS
    po=subprocess.Popen([ui],creationflags=creationflags)
    _=po.communicate()

def openDialogIfNotConnected():
    """
    If we are not connected, open the vpn dialog
    """
    if not isVpnConnected():
        print('Not connected.  Opening dialog.')
        openVpnDialog()


def cmdline(args:typing.Iterable[str])->int:
    """
    Run the command line

    :param args: command line arguments (WITHOUT the filename)
    """
    didSomething=False
    printhelp=False
    for arg in args:
        if not arg.startswith('-'):
            arg='--'+arg
        av=arg.split('=',1)
        av[0]=av[0].lower()
        if av[0] in ('-h','--help'):
            printhelp=True
        elif av[0] in ('--alladapters','--adapters'):
            for adapter in getNetworkAdapters():
                print(adapter['Name'])
                for k,v in adapter.items():
                    if k!='Name':
                        print(f'\t{k}: {v}')
            didSomething=True
        elif av[0] in ('--connected','--isconnected','--isvpnconnected'):
            print(isVpnConnected())
            didSomething=True
        elif av[0] in ('--openvpndialog','--dialog'):
            openVpnDialog()
        elif av[0] in ('--opendialogifnotconnected','--connect'):
            openDialogIfNotConnected()
            didSomething=True
        else:
            printhelp=True
    if printhelp or not didSomething:
        print('USEAGE:')
        print('  ciscoVpn [options]')
        print('OPTIONS:')
        print('  -h .............. this help')
        print('  --allAdapters ... list all adapters, whether vpn or not')
        print('  --connected ..... is vpn connected')
        print('  --dialog ........ open connection dialog')
        print('  --connect ....... open connection dialog if not connected')
        print('NOTE: "--" is optional')
        return 1
    return 0


if __name__=='__main__':
    import sys
    cmdline(sys.argv[1:])
