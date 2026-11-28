# OpenStack DevStack VM: Team Guide

Mini-project: face-recognition attendance on OpenStack DevStack (ENSA 2026).

This guide explains how to connect to the shared VM, log in to OpenStack **as yourself**, and check that everything works for you.

---

## 1. What is already set up

| Item | Value |
|---|---|
| VM (Azure) | Ubuntu 24.04, one shared machine for the whole team |
| Public IP (use this one for SSH) | `172.208.105.17` |
| VM login (shared Linux user) | `driss` |
| OpenStack services | Keystone, Nova (+Placement), Neutron, Glance, Swift, Heat |
| OpenStack project | `attendance` (shared by everybody) |
| OpenStack users | `zakaryae`, `achraf`, `driss`, `hafsa`, `hicham` (role: member, not admin) |
| Your OpenStack credentials | `~/openrc-<your-name>.sh` (in the `driss` home folder) |

Two different logins exist. Don't mix them up:

1. **The VM login** (`driss` + the SSH key `chek_key.pem`) lets you open a terminal on the machine.
2. **Your OpenStack login** (Keystone user, for example `hafsa`) tells OpenStack who you are. It is loaded from your own `openrc-<name>.sh` file.

> The private address `172.16.0.4` is only visible inside Azure. Always use `172.208.105.17` from your own PC.

---

## 2. Before you start

You need:

- Windows 10/11 with OpenSSH (already included; test with `ssh -V` in a terminal).
- The private key file **`chek_key.pem`**, sent to you privately by the project owner (not in a public group).
- Save it in `C:\Users\<you>\.ssh\chek_key.pem`.

Windows can refuse a key file that other users can read. Fix the permissions once (replace nothing, `%USERNAME%` fills itself):

```
icacls %USERPROFILE%\.ssh\chek_key.pem /inheritance:r
icacls %USERPROFILE%\.ssh\chek_key.pem /grant:r "%USERNAME%:R"
```

---

## 3. Connect to the VM

In a Windows terminal:

```
ssh -i %USERPROFILE%\.ssh\chek_key.pem driss@172.208.105.17
```

The first time, type `yes` when asked about the fingerprint. You should see a prompt like `driss@chek:~$`.

---

## 4. Run the automatic check (do this first)

Use **your own name** in lowercase: `zakaryae`, `achraf`, `hafsa`, `hicham` (or `driss`).

```bash
./team-check.sh hafsa
```

It will:

1. log you in to OpenStack as that user,
2. show your token and your Swift account,
3. run the full Swift test (create container, upload, list, download, checksum, access rules).

You should see green `PASS` lines and a last line like:

```
Result: 9 passed, 0 failed
```

**Send a screenshot of this result to the team chat.** It is the proof that your access works.

---

## 5. Work with OpenStack yourself

When you connect as `driss`, the VM asks who you are:

```
Your name (zakaryae achraf driss hafsa hicham), Enter to skip: hafsa
Logged in to OpenStack as hafsa (project attendance)
(os:hafsa) driss@chek:~$
```

Type your own name. The prompt then starts with `(os:<your-name>)`, and every `openstack` or `swift` command you run in that terminal is done as you. Nothing else to set up.

To switch identity, or if you pressed Enter by mistake:

```bash
os-login hafsa                # use your own name
echo $OS_USERNAME             # must print your name
```

The identity only lasts for that terminal, and you are asked again at each new SSH connection.

Rules for this step:

- **Only use your own file.** Check `echo $OS_USERNAME` before creating anything.

### Quick commands to try

```bash
openstack token issue            # proves your login works
openstack catalog list           # the services and their addresses
openstack image list             # Glance: available VM images
openstack flavor list            # Nova: VM sizes
openstack network list           # Neutron: networks
openstack server list            # Nova: VMs
openstack stack list             # Heat: orchestration stacks
openstack container list         # Swift: containers
```

### Swift (object storage) cheat sheet

Everyone shares the same Swift account (same project), so **put your name in the container names you create** (for example `hafsa-test`) to avoid deleting someone else's data.

```bash
openstack container create hafsa-test                  # create a container
openstack object create hafsa-test photo.jpg           # upload a file
openstack object list hafsa-test                       # list files
openstack object save --file back.jpg hafsa-test photo.jpg   # download
openstack object delete hafsa-test photo.jpg           # delete a file
openstack container delete hafsa-test                  # delete the (empty) container

swift stat hafsa-test                                  # container details
swift post -r '.r:*' hafsa-test                        # make it readable by anyone (public)
swift post -r '' hafsa-test                            # make it private again
```

Containers are **private by default**. Don't make a container public if it holds student photos.

---

## 6. Using the web dashboard (optional)

The OpenStack web dashboard (Horizon) is at `http://172.16.0.4/dashboard`, which is reachable only through an SSH tunnel.

1. On your PC, start the tunnel and leave the window open:
   ```
   ssh -i %USERPROFILE%\.ssh\chek_key.pem -D 1080 -N driss@172.208.105.17
   ```
2. In Firefox: Settings, Network Settings, Manual proxy configuration. Set SOCKS Host `127.0.0.1`, port `1080`, SOCKS v5, and tick "Proxy DNS when using SOCKS v5".
3. Open `http://172.16.0.4/dashboard` (no port in the address).
4. Log in with:
   - **User Name:** your own name (`zakaryae`, `achraf`, `hafsa`, `hicham` or `driss`)
   - **Password:** your OpenStack password. Open a normal SSH session as `driss`, type your name when asked, then run:
     ```bash
     grep OS_PASSWORD ~/openrc-<your-name>.sh
     ```
     The value after `OS_PASSWORD=` is your password. Don't share it.
   - **Domain:** `default`

What you will see: as a `member` you get the **Project** menu (Compute, Network, Object Store, Orchestration), where you can look at your containers, images, networks and Heat stacks. The **Admin** and **Identity** menus are not shown. This is the same restriction as the `403 Forbidden` in the command line, and it is expected.

Do **not** log in as `admin` unless the project owner asks you to (for example for the demo).

Close the tunnel window when you are done. Remove the proxy setting in Firefox afterwards, or use a separate Firefox profile.

---

## 7. Rules for the shared VM

- Don't run `stack.sh`, `unstack.sh` or `clean.sh`, and don't reboot, stop or resize the VM. A broken DevStack is slow to rebuild.
- Don't delete containers, images, networks or VMs you didn't create.
- Don't share your `openrc-<name>.sh` content: it contains your password.
- Don't paste passwords or tokens into chats, screenshots or Git.
- Keep the disk clean: delete large test files you no longer need.
- You have a normal (member) account. `openstack user list` returns *403 Forbidden*: this is expected, only the admin can manage users.

---

## 8. Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `Permission denied (publickey)` | Wrong option order or key path. Use `ssh -i <key> driss@172.208.105.17` (the `-i` goes first). |
| `UNPROTECTED PRIVATE KEY FILE` | Run the two `icacls` commands from section 2. |
| Connection times out | Check you use the **public** IP `172.208.105.17`, and that your network allows SSH (port 22). |
| `./team-check.sh: No such file or directory` | You are not logged in as `driss`, or not in the home folder. Run `cd ~` first. |
| `openstack: command not found` | You didn't log in to OpenStack. Run `os-login <your-name>`. |
| `Missing value auth-url required` | Same: no identity loaded in this terminal. Run `os-login <your-name>`. |
| `401 Unauthorized` | Wrong user/password, or you loaded another person's file. Reload yours. |
| `403 Forbidden` on `user list`, `service list`, etc. | Normal: these are admin-only commands. |
| Dashboard page does not load | Is the tunnel window still open? Is the URL `http://172.16.0.4/dashboard` without a port? |

If something else breaks, copy the **full error text** and send it to the team chat. Don't retry random commands.

---

## 9. For the project report

- Keep a screenshot of your `team-check.sh` result (`Result: ... 0 failed`).
- The project requires the report to include the **AI prompts** used for the deployment and for creating the Swift storage containers with **Terraform**. Save every prompt you use, with the date.
- Useful points to document: Keystone roles and projects (least privilege: members can't list users), Swift containers private by default with ACLs, and the shared project `attendance`.

---

## 10. Checklist

- [ ] I received `chek_key.pem` privately and fixed its permissions.
- [ ] I can connect: `ssh -i ... driss@172.208.105.17`.
- [ ] `./team-check.sh <my-name>` ends with `0 failed`, and I sent the screenshot.
- [ ] At login I typed my name, the prompt shows `(os:<my-name>)`, and `openstack token issue` works.
- [ ] I created, listed and deleted a test container named after me.
