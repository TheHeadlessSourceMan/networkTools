"""
Tools to list windows (NETBIOS) machines on the network and
find their ip address.
"""
import time
import typing
import subprocess
import threading


class NetbiosMachine:
    """
    Represents a NETBIOS (windows) machine on the network.
    """
    def __init__(self,name:str,ip:str,interface:str=None):
        self.name=name
        self.ip=ip
        self.interface=interface

    def __eq__(self,other):
        if isinstance(other,NetbiosMachine):
            return self.name==other.name and self.ip==other.ip
        return False

    def __hash__(self):
        return hash((self.name,self.ip))

    def __repr__(self):
        return f"{self.name} ({self.ip})"
WindowsMachine=NetbiosMachine


class NetbiosMachines:
    """
    Global list of known NETBIOS (windows) machines on the network
    """
    machines:typing.Dict[str,NetbiosMachine]={}
    oldMachines:typing.Dict[str,NetbiosMachine]={}
    onNewCallbacks:typing.List[typing.Callable[[NetbiosMachine],None]]=[]
    onRemoveCallbacks:typing.List[typing.Callable[[NetbiosMachine],None]]=[]
    pollThread:typing.Optional[threading.Thread]=None

    def __init__(self,
        onNewCallback:typing.Callable[[NetbiosMachine],None]=None,
        onRemoveCallback:typing.Callable[[NetbiosMachine],None]=None):
        """
        Initialize the WindowsMachines manager.

        :param onNewCallback: Optional callback to be called
            when a new machine is detected.
        :param onRemoveCallback: Optional callback to be called
            when a machine is removed.
        """
        if onNewCallback:
            self.onNewCallbacks.append(onNewCallback)
        if onRemoveCallback:
            self.onRemoveCallbacks.append(onRemoveCallback)
        if self.pollThread is None:
            self.pollThread=threading.Thread(
                target=self._poll_loop,daemon=True)
            self.pollThread.start()

    def _poll_loop(self):
        while True:
            self.poll()
            time.sleep(5)

    def refresh(self):
        """
        Refresh the list of machines by polling for changes.
        """
        self.poll(refresh=True)

    def poll(self,refresh:bool=False):
        """
        poll for changes to the list of machines
        If refresh is True,it will refresh the list of machines,
        otherwise it will return the last known list
        """
        if refresh:
            currentMachines=set(listNetbiosMachines("nbstat_refresh"))
        else:
            currentMachines=set(listNetbiosMachines("nbstat"))
        for m in currentMachines:
            if m.name not in self.machines:
                self.machines[m.name]=m
                for cb in self.onNewCallbacks:
                    cb(m)
        # Remove machines that are no longer found
        for name,machine in self.machines.items():
            if machine not in currentMachines:
                self.oldMachines[name]=machine
                del self.machines[name]
                for cb in self.onRemoveCallbacks:
                    cb(machine)

    def __repr__(self):
        print("Current machines:")
        lines=['\t'+str(m) for m in self.machines.values()]
        if self.oldMachines:
            lines.append("\nRecently removed machines:")
            lines.extend(['\t'+str(m) for m in self.oldMachines.values()])
        return "\n".join(lines)
WindowsMachines=NetbiosMachines


def listNetbiosMachines(
    method:typing.Literal[
        'nbstat','nbstat_refresh','net_view','powershell']='nbstat'
    )->typing.Generator[NetbiosMachine,None,None]:
    """
    List Windows machines on the network using the specified method.

    NOTE: using the WindowsMachines class is generally better.
    """
    try:
        # Run the command to list Windows machines
        if method=='net_view':
            result=subprocess.run(['net','view'],
                capture_output=True,text=True,check=True)
            # Print the output
            print("List of Windows machines on the network:")
            print(result.stdout)
        elif method=='powershell':
            result=subprocess.run(
                ['powershell',
                    '-Command',
                    'Get-ADComputer -Filter * | Select-Object Name'],
                capture_output=True,text=True,check=True)
            # Print the output
            print("List of Windows machines from Active Directory:")
            print(result.stdout)
        elif method=='nbstat':
            result=subprocess.run(['nbtstat','-c'],
                capture_output=True,text=True,check=True)
            # Print the output
            #print("List of Windows machines using nbstat:")
            #print(result.stdout)
            #parse the output to extract machine names and IP addresses
            adapter="Unknown"
            for line in result.stdout.splitlines():
                stripped_line=line.strip()
                if not stripped_line:
                    continue
                if line==stripped_line:
                    if not line.startswith('Node '):
                        adapter=stripped_line.split(':',1)[0]
                    continue
                if stripped_line.startswith('No names'):
                    continue
                parts=stripped_line.split('<')
                if len(parts)==2:
                    name=parts[0].strip()
                    ip=parts[1].split()[2]
                    yield NetbiosMachine(name,ip,adapter)
        elif method=='nbstat_refresh':
            result=subprocess.run(['nbtstat','-R'],
                capture_output=True,text=True,check=True)
            # Print the output
            print("Refreshed the nbstat cache:")
            print(result.stdout)
            result=subprocess.run(['nbtstat','-c'],
                capture_output=True,text=True,check=True)
            return listNetbiosMachines(method='nbstat')
        else:
            print(f"Unknown method: {method}")
    except subprocess.CalledProcessError as e:
        print(f"Error listing Windows machines: {e.stderr}")
listWindowsMachines=listNetbiosMachines


def example():
    """
    Example usage of the WindowsMachines class.
    """
    def added(machine: NetbiosMachine):
        print(f"Added: {machine}")
    def removed(machine: NetbiosMachine):
        print(f"Removed: {machine}")
    wm=WindowsMachines(onNewCallback=added,onRemoveCallback=removed)
    while True:
        time.sleep(2*60)
        print(wm)


if __name__=="__main__":
    example()
