---
title: Containers, Docker and LXD
description: Why membership of the docker or lxd group, a mounted Docker socket, a privileged container or a dangerous capability is equivalent to root on the host, how to tell whether you are inside a container, and the read-only checks, detection and hardening that follow.
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md §11, §14
related:
  - linux-security/index
  - linux-security/file-permissions
  - linux-security/suid-and-capabilities
  - linux-security/kernel-vulnerabilities
references:
  - docker-security
  - docker-postinstall
  - docker-rootless
  - lxd-security-harden
  - man-capabilities
  - man-user-namespaces
  - attack-t1611
  - cwe-250
  - cis-benchmarks
---

## Overview

Container platforms run a privileged daemon (Docker's `dockerd`, LXD) that
creates containers on request. Anyone who can talk to that daemon can ask it
to create a container that mounts the host's root file system or runs with
full privileges, which makes access to the daemon equivalent to root on the
host. From the other side, a container started with too many privileges can
reach the host it runs on (ATT&CK T1611). This topic comes from the earlier
repository page; the OSCP and OSEP notes do not cover it.

## Purpose

- Recognise accounts and containers that are root-equivalent.
- Tell whether a shell is inside a container, and how isolated it is.
- Harden Docker and LXD hosts against both paths.

## Technical explanation

### The docker and lxd groups

Docker's documentation states it directly: the `docker` group grants
root-level privileges. Members can write to the daemon's Unix socket
(`/var/run/docker.sock`), and the daemon runs as root, so they can start a
container with the host's `/` bind-mounted and change any file through it.
LXD's hardening guide says the same of the `lxd` group: its members have full
administrative control of LXD, including attaching host paths to instances
and creating privileged containers. The earlier repository page gives the
one-line `docker run` and `lxc` command sequences that do this; they are not
reproduced.

The same applies to:

- a Docker socket mounted into a container (`-v /var/run/docker.sock:...`),
  which gives that container control of the host's daemon;
- the Docker API exposed on TCP (ports 2375 without TLS, 2376 with TLS) to a
  network, which gives control to anyone who can connect;
- sudo rules that allow `docker` or `lxc` with any arguments.

### Escaping from a container

A container is a set of namespaces, cgroups, capabilities and a seccomp and
MAC (AppArmor or SELinux) profile around ordinary host processes. It shares
the host kernel. Escapes come from removing those layers:

- **Privileged containers** (`--privileged`, or LXD
  `security.privileged=true`) get all capabilities and access to host
  devices; the host's disks can be mounted from inside.
- **Dangerous capabilities** such as `CAP_SYS_ADMIN`, `CAP_SYS_PTRACE`,
  `CAP_SYS_MODULE` or `CAP_DAC_READ_SEARCH` re-open host access. The
  cgroup v1 `release_agent` technique the earlier page mentions needs
  `CAP_SYS_ADMIN` and lets a container make the host run a program.
- **Host namespaces** (`--pid=host`, `--net=host`) or host paths mounted
  read-write (`/`, `/proc`, `/var/run`) expose host processes and files;
  with the host PID namespace and enough privilege, `nsenter --target 1`
  enters the host's namespaces.
- **Kernel vulnerabilities**, because the kernel is shared; see
  [Kernel and package vulnerabilities](kernel-vulnerabilities.md).

### Am I in a container?

Signs include a `/.dockerenv` file, container names in `/proc/1/cgroup` (on
cgroup v1 hosts; cgroup v2 often shows only `0::/`), PID 1 not being an init
system, a small process list, and a host name that looks like a container ID.
`systemd-detect-virt -c` names the container technology where systemd is
installed. `capsh --print` or the `CapEff:` line of `/proc/self/status`
shows how many capabilities the container kept.

## Relevant tools

| Tool | Use here |
|---|---|
| [Docker CLI](tool:docker-cli) | Shows daemon security options and container configuration |
| [lxc](tool:lxc) | Lists LXD instances and their configuration |
| [linPEAS](tool:linpeas) | Detects containers, exposed sockets and dangerous capabilities |
| [getcap](tool:getcap) | File capabilities inside an image |

## Safe technical references

Whether the current user is in a root-equivalent group, and who is:

```bash class=assessment
id
```

```bash class=assessment
getent group docker lxd
```

Who can use the Docker socket:

```bash class=assessment
ls -l /var/run/docker.sock /run/docker.sock 2>/dev/null
```

Whether the current shell is in a container:

```bash class=assessment
ls -la /.dockerenv 2>/dev/null; cat /proc/1/cgroup
```

```bash class=assessment
systemd-detect-virt -c
```

Capabilities of the current process, and mounts that come from the host:

```bash class=assessment
capsh --print
```

```bash class=assessment
grep -E '^Cap(Prm|Eff)' /proc/self/status
```

```bash class=assessment
findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS
```

Daemon security settings (rootless, user namespaces, seccomp, AppArmor or
SELinux):

```bash class=administration
docker info --format '{{.SecurityOptions}}'
```

Running containers that are privileged, share host namespaces, or mount the
Docker socket (on a host you administer):

```bash class=defensive
docker ps -q | xargs -r docker inspect --format '{{.Name}} privileged={{.HostConfig.Privileged}} pid={{.HostConfig.PidMode}} net={{.HostConfig.NetworkMode}} binds={{.HostConfig.Binds}}'
```

LXD instances configured as privileged:

```bash class=defensive
lxc list -c ns --format csv | cut -d, -f1 | xargs -r -I{} sh -c 'echo "{}: $(lxc config get {} security.privileged)"'
```

## Important parameters

| Option | Where | Meaning |
|---|---|---|
| `--privileged` | `docker run` | All capabilities and host devices; no confinement |
| `--cap-add`, `--cap-drop` | `docker run` | Add or remove capabilities |
| `--pid=host`, `--net=host` | `docker run` | Share the host's process or network namespace |
| `-v <host-path>:<container-path>` | `docker run` | Bind-mount a host path |
| `--security-opt no-new-privileges` | `docker run` | Stop setuid programs from gaining privileges in the container |
| `userns-remap` | `daemon.json` | Map container root to an unprivileged host user |
| `security.privileged` | LXD instance config | Privileged container (no user-namespace mapping) |
| `-c` | `systemd-detect-virt` | Detect container virtualisation only |

## Common mistakes

- Adding developers to the `docker` group as a convenience, without treating
  it as granting root.
- Mounting the Docker socket into CI runners or monitoring containers that
  run untrusted code.
- Running containers with `--privileged` to fix a permission error.
- Concluding that a container is safe because its processes do not run as
  root: capabilities, mounts and the shared kernel matter more.
- Relying on `/.dockerenv` alone; other runtimes do not create it.

## Detection opportunities

- Container creation with `--privileged`, host namespaces, or host paths
  such as `/`, `/etc` or `/var/run/docker.sock` mounted (Docker daemon events
  and audit logs, `docker events`, Kubernetes admission and audit logs).
- Changes to the membership of `docker` and `lxd` groups.
- Processes inside containers running `mount`, `nsenter`, `insmod` or
  writing to cgroup `release_agent` files.
- Connections to the Docker API on TCP 2375 or 2376 from unexpected hosts.

## Mitigation

- Treat `docker` and `lxd` group membership as root; grant it only to
  administrators, or use rootless Docker so the daemon has no root to give.
- Never expose the Docker API on TCP without TLS client authentication, and
  never mount the socket into untrusted containers.
- Run containers with the default seccomp and AppArmor or SELinux profiles,
  drop all capabilities and add back only what is needed, and set
  `no-new-privileges`.
- Use user-namespace remapping (`userns-remap`) or LXD's default
  unprivileged containers; avoid `security.privileged`.
- Patch the host kernel, and follow the CIS Docker Benchmark.
