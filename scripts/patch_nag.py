import re, shutil, time
base="/usr/share/javascript/proxmox-widget-toolkit/"
# 1) proxmoxlib.js
p=base+"proxmoxlib.js"
s=open(p,encoding="utf-8").read()
if "/*nag-patched*/" not in s:
    shutil.copy2(p, p+".orig")
    pat=re.compile(r"if \(\s*res === null \|\|\s*res === undefined \|\|\s*!res \|\|\s*res\.data\.status\.toLowerCase\(\) !== 'active'\s*\) \{")
    s2,n=pat.subn("if (false /*nag-patched*/) {", s, count=1)
    assert n==1, "js pattern not matched"
    open(p,"w",encoding="utf-8").write(s2); print("patched proxmoxlib.js")
else: print("proxmoxlib.js already patched")
# 2) proxmoxlib.min.js
p=base+"proxmoxlib.min.js"
s=open(p,encoding="utf-8").read()
if "/*nag-patched*/" not in s:
    shutil.copy2(p, p+".orig")
    pat=re.compile(r'null!=e&&e&&"active"===e\.data\.status\.toLowerCase\(\)\?a\(\):Ext\.Msg\.show\(\{title:gettext\("No valid subscription"\),icon:Ext\.Msg\.WARNING,message:Proxmox\.Utils\.getNoSubKeyHtml\(e\.data\.url\),buttons:Ext\.Msg\.OK,callback:function\(e\)\{"ok"===e&&a\(\)\}\}\)')
    s2,n=pat.subn("a()/*nag-patched*/", s, count=1)
    if n!=1:
        print("min.js pattern not matched, count=",n)
    else:
        open(p,"w",encoding="utf-8").write(s2); print("patched proxmoxlib.min.js")
else: print("min.js already patched")
