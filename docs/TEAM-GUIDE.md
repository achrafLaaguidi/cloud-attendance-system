# OpenStack Team Guide
 
Everything you need to use our OpenStack cloud, in the simplest way possible.
 
---
 
## 1. What we built
 
One shared virtual machine on Azure runs **OpenStack** (installed with DevStack). It has six services:
 
| Service | What it does, in one line |
|---|---|
| **Keystone** | Logins and permissions. Decides who you are and what you can do. |
| **Nova** | Creates and runs virtual machines. |
| **Neutron** | Networks: connects the virtual machines and controls who can reach them. |
| **Glance** | Stores the images (templates) that virtual machines start from. |
| **Swift** | Stores files (like the student photos) as objects in containers. |
| **Heat** | Builds a whole setup (VMs, networks...) from one template file. |
 
Everything was tested and works: all six services are running, and Swift was tested from the command line.
 
---
 
## 2. Three things to know
 
1. **One shared VM login, but your own OpenStack identity.**
   Everyone connects to the VM with the same user `driss` and the same key. Then you type your name, and from that moment every OpenStack command is done **as you**.
2. **Two addresses.**
   - `172.208.105.17` = public address. Use it for SSH from your PC.
   - `172.16.0.4` = private address. It only works through the tunnel (see the dashboard part).
3. **Everyone is a "member" of the project `attendance`.**
   You can create and use things (containers, networks, stacks). You **cannot** manage users: this is on purpose, and `openstack user list` gives `403 Forbidden`. This is normal.
---
 
## 3. Before you start
 
You need the private key file **`chek_key.pem`**. The project owner sends it to you privately (never in a public group).
 
1. Save it as `C:\Users\<you>\.ssh\chek_key.pem`.
2. In a Windows terminal, run these two lines once (Windows refuses keys that others can read):
```
icacls %USERPROFILE%\.ssh\chek_key.pem /inheritance:r
icacls %USERPROFILE%\.ssh\chek_key.pem /grant:r "%USERNAME%:R"
```
 
---
 
## 4. Use OpenStack from the command line
 
### Step 1. Connect
 
```
ssh -i %USERPROFILE%\.ssh\chek_key.pem driss@172.208.105.17
```
 
Type `yes` the first time.
 
### Step 2. Type your name
 
The VM asks:
 
```
Your name (achraf driss hafsa hicham zakaryae), Enter to skip:
```
 
Type **your own name** (lowercase), for example `hafsa`. You should see:
 
```
Logged in to OpenStack as hafsa (project attendance)
(os:hafsa) driss@chek:~$
```
 
The `(os:hafsa)` at the start of the line tells you who you are. **Check it before you create or delete anything.**
 
### Step 3. Run the automatic check
 
```bash
./team-check.sh hafsa
```
 
Use your own name. The last line must be:
 
```
Result: 9 passed, 0 failed
```
 
**Send a screenshot of it to the team chat.** It proves your access works.
 
### Step 4. Switch identity (only if needed)
 
If you pressed Enter by mistake, or you want to change user in the same terminal:
 
```bash
os-login hafsa
echo $OS_USERNAME        # must print your name
```
 
The identity only lasts for the current terminal. At every new connection, type your name again.
 
---
 
## 5. Use the web dashboard (Horizon)
 
The dashboard is a website that does the same as the commands, with clicks. It is only reachable through an **SSH tunnel**.
 
### Step 1. Start the tunnel
 
On your PC, in a Windows terminal. **Leave the window open.** It prints nothing when it works.
 
```
ssh -i %USERPROFILE%\.ssh\chek_key.pem -D 1080 -N driss@172.208.105.17
```
 
### Step 2. Tell Firefox to use the tunnel
 
Firefox, Settings, Network Settings, **Manual proxy configuration**:
 
- SOCKS Host: `127.0.0.1`, Port: `1080`
- Choose **SOCKS v5**
- Tick **Proxy DNS when using SOCKS v5**
- Leave the HTTP / HTTPS proxy fields **empty**
### Step 3. Open the address
 
```
http://172.16.0.4/dashboard
```
 
(`http`, not `https`, and no port number.)
 
### Step 4. Log in
 
| Field | Value |
|---|---|
| User Name | your own name, for example `hafsa` |
| Password | your OpenStack password (see below) |
| Domain | `default` |
 
To read your password, connect to the VM (part 4, steps 1 and 2) and run:
 
```bash
grep OS_PASSWORD ~/openrc-hafsa.sh
```
 
The text after `OS_PASSWORD=` is your password. Don't share it.
 
### What you will see
 
The **Project** menu: Compute, Network, **Object Store > Containers**, Orchestration. You will not see the Admin or Identity menus. That is normal for a member.
 
### When you finish
 
Close the tunnel window and turn the proxy **off** in Firefox. Otherwise all your browsing goes through the VM.
 
---
 
## 6. Commands to try
 
Load your identity first (part 4). Then:
 
```bash
openstack token issue          # proves your login works
openstack catalog list         # the services and their addresses
openstack image list           # Glance: images (you should see cirros)
openstack flavor list          # Nova: VM sizes
openstack network list         # Neutron: networks
openstack server list          # Nova: virtual machines
openstack stack list           # Heat: stacks (empty is normal)
openstack container list       # Swift: containers
swift stat                     # Swift: account summary
```
 
### Swift (files) in six lines
 
We all share one Swift storage. **Put your name in the names you create** (`hafsa-test`), so you don't delete a teammate's data.
 
```bash
openstack container create hafsa-test                       # create a container
openstack object create hafsa-test photo.jpg                # upload a file
openstack object list hafsa-test                            # list the files
openstack object save --file back.jpg hafsa-test photo.jpg  # download it
openstack object delete hafsa-test photo.jpg                # delete the file
openstack container delete hafsa-test                       # delete the empty container
```
 
Containers are **private by default**. Never make a container with student photos public.
 
---
 
## 7. Rules
 
- Don't run `stack.sh`, `unstack.sh` or `clean.sh`, and don't stop, reboot or resize the VM.
- Only use **your own** identity. Check the `(os:...)` prefix.
- Don't delete things you didn't create.
- Don't share your password or paste it into chats or Git.
- Delete large test files when you are done (the disk is limited).
- Keep **every AI prompt** you use for the deployment or for Terraform. The report needs them.
---
 
## 8. Problems and fixes
 
| What you see | What to do |
|---|---|
| `Permission denied (publickey)` | Put `-i <key>` right after `ssh`, and check the key path. |
| `UNPROTECTED PRIVATE KEY FILE` | Run the two `icacls` lines from part 3. |
| Connection times out | Use the **public** address `172.208.105.17`. Ask the owner if the VM is on. |
| `openstack: command not found` or `Missing value auth-url` | You have no identity in this terminal. Run `os-login <your-name>`. |
| `401 Unauthorized` | Wrong user or password. Reload your own identity with `os-login`. |
| `403 Forbidden` on `user list` | Normal. Only the admin can do this. |
| Dashboard does not open | Is the tunnel window still open? Is the address `http://172.16.0.4/dashboard`? Is Firefox set to SOCKS `127.0.0.1:1080`? |
| Dashboard shows the admin account | Click your name (top right), then **Sign Out**, and log in as yourself. |
 
For anything else, copy the **full error text** and send it to the team chat.
 
---
 
## 9. Checklist
 
- [ ] I have `chek_key.pem` and fixed its permissions.
- [ ] I connected: `ssh -i ... driss@172.208.105.17`.
- [ ] I typed my name and my prompt shows `(os:<my-name>)`.
- [ ] `./team-check.sh <my-name>` ends with `0 failed`, and I sent the screenshot.
- [ ] I logged in to the dashboard with my own user.
- [ ] I created, listed and deleted a test container with my name in it.
---
 
## Appendix: one-time setup (project owner only)
 
Teammates can skip this part. It records how the VM was prepared, in case it needs to be redone.
 
1. **Install** (Ubuntu 24.04, inside `tmux`): `sudo HOST_IP=172.16.0.4 ENABLE_HORIZON=true ./install-devstack.sh`
2. **Create the OpenStack users** (members of `attendance`): `sudo env PATH=/opt/stack/data/venv/bin:$PATH ./add-team-users.sh zakaryae achraf driss hafsa hicham`
3. **Copy each person's credentials** into the `driss` home:
```bash
for n in zakaryae achraf driss hafsa hicham; do
  sudo cat /home/$n/openrc.sh > ~/openrc-$n.sh
  grep -q 'venv/bin' ~/openrc-$n.sh || echo 'export PATH=/opt/stack/data/venv/bin:$PATH' >> ~/openrc-$n.sh
  chmod 600 ~/openrc-$n.sh
done
```
4. **Login prompt** in `~/.bashrc` of `driss` (the prompt variable must **not** be exported and must **not** start with `OS_`, otherwise the OpenStack client breaks):
```bash
os-login() {
  local name="${1:-}"
  if [[ -z "$name" ]]; then
    read -r -p "Your name ($(ls ~ | sed -n 's/^openrc-\(.*\)\.sh$/\1/p' | tr '\n' ' ')), Enter to skip: " name
    [[ -z "$name" ]] && return 0
  fi
  if [[ ! -f "$HOME/openrc-$name.sh" ]]; then echo "Unknown name: $name"; return 1; fi
  source "$HOME/openrc-$name.sh"
  MY_PS1_BASE="${MY_PS1_BASE:-$PS1}"
  PS1="(os:$OS_USERNAME) $MY_PS1_BASE"
  echo "Logged in to OpenStack as $OS_USERNAME (project $OS_PROJECT_NAME)"
}
if [[ $- == *i* && -n "${SSH_CONNECTION:-}" && -z "${OS_USERNAME:-}" ]]; then
  os-login
fi
```
5. **Check script** `~/team-check.sh <name>`: loads `~/openrc-<name>.sh`, shows the token and Swift account, then runs `/opt/stack/test-swift.sh` (make it readable with `sudo chmod 755 /opt/stack/test-swift.sh`).
6. **Full check** `~/final-check.sh`: lists services, Nova, Neutron, Glance, Heat, runs the Swift test and shows the Keystone users. Save its output for the report.
7. Ask for an **Azure snapshot** once everything passes.
 
