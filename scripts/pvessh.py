import sys, os, paramiko
host=os.environ.get("PVE_HOST","192.168.1.2"); user=os.environ.get("PVE_USER","root"); pw=os.environ.get("PVE_PASS","")
def run(cmd, timeout=180, stdin_data=None):
    c=paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(host, username=user, password=pw, timeout=15, banner_timeout=15, auth_timeout=15)
    stdin,stdout,stderr=c.exec_command(cmd, timeout=timeout)
    if stdin_data:
        stdin.write(stdin_data); stdin.flush(); stdin.channel.shutdown_write()
    out=stdout.read().decode('utf-8','replace'); err=stderr.read().decode('utf-8','replace')
    rc=stdout.channel.recv_exit_status(); c.close()
    return rc,out,err
if __name__=="__main__":
    cmd=" ".join(sys.argv[1:]) if len(sys.argv)>1 else sys.stdin.read()
    data=sys.stdin.buffer.read() if not sys.stdin.isatty() else None
    rc,out,err=run(cmd, stdin_data=data)
    print(out,end="")
    if err: print("STDERR:",err,file=sys.stderr)
    sys.exit(rc)
