---
title: Windows services, unquoted paths and DLL hijacking
description: How Windows services start and whose rights they run with, and the four ways a weak service configuration gives a low-privileged user that account — writable service permissions, writable binaries, writable registry keys and unquoted paths — plus DLL search order hijacking, with the source notes' errors on path resolution and the search order corrected, read-only audit commands, detection and fixes.
class: sensitive
status: unverified
origin: privilege-escalation/windows-privesc.md §4, §9, §12
related:
  - windows-security/index
  - windows-security/enumeration
  - windows-security/registry-and-scheduled-tasks
  - windows-security/privileges-and-tokens
  - windows-security/assessment-tools
  - credentials/credential-hunting
  - defense-evasion/payloads-and-frameworks
references:
  - ms-service-security
  - ms-service-user-accounts
  - ms-sc-qc
  - ms-sc-sdshow
  - ms-sc-query
  - ms-get-service
  - ms-get-ciminstance
  - ms-icacls
  - ms-get-acl
  - ms-createprocess
  - ms-dll-search-order
  - ms-dll-security
  - ms-sysinternals-accesschk
  - ms-sysinternals-procmon
  - ms-event-4697
  - ms-sysmon
  - attack-t1543-003
  - attack-t1574-001
  - attack-t1574-009
  - attack-t1574-010
  - attack-t1574-011
---

## Overview

A Windows service is a program the Service Control Manager (SCM) starts,
usually at boot, under an account chosen at installation: often
LocalSystem, sometimes LOCAL SERVICE, NETWORK SERVICE, a virtual account or
a named user. If a low-privileged user can change *what* the SCM starts, or
*which file* the started program loads, their code runs with the service's
account. Each of the classic service misconfigurations is a variation on
that: the user can reconfigure the service, overwrite its program, edit its
registry key, plant a program where an unquoted path will find it first, or
plant a DLL where the program will look for one.

The notes cover this in OSCP 7.5 to 7.7, OSEP 7.6 and sections 4, 9 and 12
of the earlier Windows file. Their checks are kept, with corrections; their
payloads (a C program and a DLL that each create an administrator with a
hard-coded name and password, and reverse-shell executables) are not
reproduced.

## Purpose

- List services, the accounts they run as and the programs they start.
- Check who can change each service, its program file, its directory and its
  registry key.
- Find unquoted service paths and judge whether they are exploitable.
- Understand where Windows looks for DLLs, and find writable directories it
  searches.

## Technical explanation

### How a service is defined

Each service has a key under
`HKLM\SYSTEM\CurrentControlSet\Services\<name>`. The values that matter
here are `ImagePath` (the command line the SCM runs), `ObjectName` (the
account), `Start` (2 automatic, 3 manual, 4 disabled) and the service's own
security descriptor, which controls who may query, start, stop and
reconfigure it. `sc.exe qc <name>` shows the configuration and
`sc.exe sdshow <name>` the security descriptor in SDDL. In PowerShell,
`sc` is an alias for `Set-Content`; type `sc.exe`.

`Get-CimInstance Win32_Service` returns the same data as objects, with the
command line in `PathName` and the account in `StartName`.

### Writable service configuration

If the service's security descriptor grants a user `SERVICE_CHANGE_CONFIG`,
`WRITE_DAC`, `WRITE_OWNER` or `SERVICE_ALL_ACCESS`, that user can point the
service at a different program, or change the account it runs as. The
earlier file shows this with `sc config ... binpath=` and with PowerUp's
`Invoke-ServiceAbuse`. To take effect the user also needs to restart the
service (`SERVICE_START` and `SERVICE_STOP`) or wait for a reboot.

[AccessChk](tool:accesschk) answers the question directly: `-c` selects
services, `-w` shows only write access, `-u` suppresses errors, `-q` the
banner and `-v` lists the specific rights. The earlier file's
`accesschk.exe /accepteula -uwcqv "Authenticated Users" *` is correct and
worth repeating for `Users`, `Everyone`, `INTERACTIVE` and the current user.

### Writable service binaries

OSCP 7.5.1 and OSEP 7.6.1: if a user can modify the program file a service
runs, replacing it runs the replacement as the service account at the next
start. In `icacls` output, look for `(F)` full control, `(M)` modify or
`(W)` write granted to `Everyone`, `BUILTIN\Users`, `Authenticated Users` or
the current user. `(I)` marks an inherited entry, so a writable binary often
means a writable parent directory, which also allows adding new files next to
the program (see DLL hijacking below).

Restarting the service needs the rights above, or a reboot. The notes check
for SeShutdownPrivilege before `shutdown /r`; on workstations ordinary users
hold it, on servers only administrators and Backup Operators do by default.

Corrections to the notes' supporting commands (OSCP 7.5.2, OSEP 7.6.2):

- The "script to find services with weak permissions" strips quotes from
  `PathName` and tests the result as a path. A `PathName` that includes
  arguments (`svchost.exe -k netsvcs`) is then never found, so the script
  silently skips most services. The version under
  [Safe technical references](#safe-technical-references) separates the
  program from its arguments.
- `Win32_Service` has no `DependentServices` property; the dependency
  command returns nothing. `Get-Service` exposes `DependentServices` and
  `ServicesDependedOn`.
- `Get-WindowsUpdateLog` merges Windows Update trace files into a readable
  `WindowsUpdate.log`. It says nothing about whether an update will replace a
  modified file.
- Filtering `Get-WinEvent -LogName System` with `Where-Object` reads the whole
  log; `-FilterHashtable` with the Service Control Manager event IDs is
  faster and exact.

The notes also suggest static analysis of unusual service programs with
`strings`, FLARE FLOSS and dnSpy, because custom services sometimes contain
hard-coded credentials. That is sound practice; found credentials are
handled as described in
[Credential hunting](../credentials/credential-hunting.md).

### Writable service registry keys

Section 4(d) of the earlier file: if a user can write the service's registry
key, they can change `ImagePath` without touching the SCM's security
descriptor. `accesschk -kvuqsw "Authenticated Users"
HKLM\System\CurrentControlSet\Services` lists such keys (`-k` registry,
`-s` recurse).

### Unquoted service paths

When a service's `ImagePath` contains spaces and is not quoted, the SCM
cannot tell where the program name ends. Windows resolves it the way
`CreateProcess` does with no separate application name: it tries each
prefix that ends at a space, shortest first, adding `.exe`, and runs the
first one that exists. For

`C:\Program Files\Vendor App\Service Host\svc.exe`

the candidates are, in order:

1. `C:\Program.exe`
2. `C:\Program Files\Vendor.exe`
3. `C:\Program Files\Vendor App\Service.exe`
4. `C:\Program Files\Vendor App\Service Host\svc.exe`

OSCP 7.7 gets this wrong. It says Windows first tries the full path and
then the shorter ones, which is the reverse order, and its candidate list
for `C:\Program Files\MyApp\app.exe` includes `C:\Program Files\MyApp.exe`.
That path has only one space, so the only candidates are `C:\Program.exe`
and the full path. Its exploitation step copies a file to
`C:\Program Files\ExampleApp\Current.exe`, which is not a candidate for any
path. The earlier file's worked example makes the same kind of mistake: for
`C:\Program Files\Vuln App\svc.exe` the planted file must be
`C:\Program Files\Vuln.exe`, in `C:\Program Files`, not a file inside a
`Vuln` folder.

An unquoted path is only exploitable if the user can create a file at one of
the candidate locations. By default ordinary users cannot create files in
`C:\` or `C:\Program Files`, so exploitable cases almost always involve
software installed under a custom directory, such as `C:\Apps\Vendor Tool\`,
that inherited a permissive ACL. Unquoted paths are still worth fixing: the
fix is a pair of quotes.

The notes' detection command uses `wmic`, which is being removed from
Windows (see [Enumeration](enumeration.md)); a PowerShell equivalent is
below.

### DLL search order hijacking

A program that loads a DLL by name, rather than by full path, gets it from
the first location in the DLL search order that contains a file of that
name. A user who can write to a location searched before the real DLL's, or
to any searched location when the DLL does not exist at all, gets their code
loaded into the program, with its privileges.

OSCP 7.6 lists six directories. Microsoft's documented order for desktop
applications, with safe DLL search mode on (the default), is:

1. Checks that happen before any directory search: DLL redirection, API
   sets, side-by-side manifest redirection, DLLs already loaded into the
   process, and the **KnownDLLs** list. A DLL on the KnownDLLs list is always
   loaded from `System32` and cannot be hijacked by search order.
2. The directory the application was loaded from.
3. The system directory, `C:\Windows\System32`.
4. The 16-bit system directory, `C:\Windows\System`. The notes give it as
   `C:\Windows\System32\System`, which does not exist.
5. The Windows directory, `C:\Windows`.
6. The current directory.
7. The directories in the `PATH` environment variable.

With safe DLL search mode off, the current directory moves up to second
place. Programs can also change the order: `SetDefaultDllDirectories` and
`LoadLibraryEx` flags such as `LOAD_LIBRARY_SEARCH_SYSTEM32` restrict it.

For services, the useful cases are:

- **A writable application directory.** If the service's own folder is
  writable, a DLL placed there is found first. This is the same ACL problem
  as a writable binary.
- **A missing DLL and a writable `PATH` directory.** Many programs try to
  load optional DLLs that do not exist on a given system. The search then
  runs to the end of `PATH`. If the *system* `PATH` contains a directory
  ordinary users can write to (installers for language runtimes and tools
  have done this), any SYSTEM service that looks for a missing DLL will load
  one planted there.

Sections 9 and 12 of the earlier file describe the standard way to find
candidates in a lab: run [Process Monitor](tool:process-monitor) (it
requires administrative rights), filter for `Result is NAME NOT FOUND` and
`Path ends with .dll`, and look for privileged processes probing writable
directories. The notes also name Dependency Walker, which predates API sets
and reports false missing dependencies on current Windows.

The notes then replace an existing DLL with one that adds an administrator,
or with a reverse-shell DLL. The DLL hijacking technique as a whole is
covered under [ATT&CK T1574.001](https://attack.mitre.org/techniques/T1574/001/).

### Automating the checks

PowerUp, from the PowerSploit project, contains both check functions and
abuse functions. The check functions are read-only:
`Get-ModifiableServiceFile`, `Get-ModifiableService`,
`Get-UnquotedService`, `Get-ModifiablePath` and `Find-PathDLLHijack`.
`Install-ServiceBinary`, `Write-ServiceBinary`, `Invoke-ServiceAbuse` and
`Write-HijackDll` modify the system. See
[Assessment tools](assessment-tools.md) for how to load it.

## Relevant tools

- [AccessChk](tool:accesschk) for service, file and registry permissions.
- [icacls](tool:icacls) for file and directory ACLs.
- [Process Monitor](tool:process-monitor) for observing DLL searches.
- [PowerUp](tool:powerup), [SharpUp](tool:sharpup),
  [PrivescCheck](tool:privesccheck) and [winPEAS](tool:winpeas), which
  automate all of the checks on this page.

## Safe technical references

Services that run something outside `C:\Windows`, with their accounts:

```powershell class=assessment
Get-CimInstance -ClassName Win32_Service | Where-Object { $_.PathName -notmatch 'C:\\Windows\\' } | Select-Object Name, StartName, StartMode, State, PathName | Sort-Object Name
```

One service's configuration and security descriptor:

```cmd class=assessment
sc.exe qc Spooler
sc.exe sdshow Spooler
```

Services that a group can reconfigure, and the rights the current user has
on one service:

```cmd class=assessment
accesschk.exe -accepteula -uwcqv "Authenticated Users" *
accesschk.exe -accepteula -ucqv Spooler
```

Service program files that common groups can modify. The program path is
separated from its arguments before the check:

```powershell class=assessment
Get-CimInstance -ClassName Win32_Service | ForEach-Object {
    $svc = $_
    if ($svc.PathName -match '^\s*"([^"]+)"') { $exe = $Matches[1] }
    elseif ($svc.PathName -match '^\s*(.+?\.exe)') { $exe = $Matches[1] }
    else { return }
    $exe = [Environment]::ExpandEnvironmentVariables($exe)
    if (-not (Test-Path -LiteralPath $exe)) { return }
    (Get-Acl -LiteralPath $exe).Access |
        Where-Object { $_.AccessControlType -eq 'Allow' -and
                       $_.IdentityReference -match 'Everyone|BUILTIN\\Users|Authenticated Users|INTERACTIVE' -and
                       $_.FileSystemRights -match 'Write|Modify|FullControl' } |
        ForEach-Object { [pscustomobject]@{ Service = $svc.Name; Program = $exe; Identity = $_.IdentityReference; Rights = $_.FileSystemRights } }
}
```

Unquoted service paths that contain a space before the program name:

```powershell class=assessment
Get-CimInstance -ClassName Win32_Service | Where-Object { $_.PathName -and $_.PathName -notmatch '^\s*"' -and ($_.PathName -split '\.exe')[0] -match ' ' } | Select-Object Name, StartName, StartMode, PathName
```

Permissions on a directory that an unquoted path or a DLL search passes
through:

```cmd class=assessment
icacls "C:\Apps\Vendor Tool"
```

Service registry keys a group can write:

```cmd class=assessment
accesschk.exe -accepteula -kvuqsw "Authenticated Users" HKLM\System\CurrentControlSet\Services
```

Directories in the system `PATH`, with their ACLs:

```powershell class=assessment
[Environment]::GetEnvironmentVariable('Path', 'Machine') -split ';' | Where-Object { $_ } | ForEach-Object { icacls $_ }
```

A service's dependencies, from the property that exists:

```powershell class=assessment
Get-Service -Name Spooler | Select-Object Name, @{n='DependsOn';e={$_.ServicesDependedOn.Name -join ', '}}, @{n='Dependents';e={$_.DependentServices.Name -join ', '}}
```

Recent service installations, start-type changes and state changes:

```powershell class=defensive
Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Service Control Manager'; Id = 7045, 7040, 7036 } -MaxEvents 50 | Select-Object TimeCreated, Id, Message
```

## Important parameters

| Item | Meaning |
|---|---|
| `SERVICE_CHANGE_CONFIG` | Right to change a service's program, account and start type |
| `WRITE_DAC`, `WRITE_OWNER` | Rights to change the service's permissions or owner, and so grant oneself any right |
| `SERVICE_START`, `SERVICE_STOP` | Rights to start and stop; needed to make a change take effect without a reboot |
| `icacls` `(F)`, `(M)`, `(W)`, `(I)` | Full control, modify, write, inherited |
| `accesschk` `-c`, `-k`, `-w`, `-u`, `-q`, `-v`, `-s` | Services, registry keys, write access only, no errors, no banner, detailed rights, recurse |
| `ImagePath` / `PathName` | The command line the SCM runs; must be quoted if the program path has spaces |
| `Start` | 2 automatic, 3 manual, 4 disabled |
| KnownDLLs | `HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\KnownDLLs`; DLLs always loaded from `System32` |

## Common mistakes

- Typing `sc` in PowerShell, which runs `Set-Content`.
- Testing `PathName` as a file path without removing the arguments.
- Getting the unquoted-path order backwards, or planting the file in the
  wrong directory.
- Reporting an unquoted path as exploitable without checking that any
  candidate location is writable.
- Using `C:\Windows\System32\System` as the 16-bit system directory, or
  forgetting KnownDLLs.
- Replacing a binary or DLL in a lab and not restoring it, leaving a broken
  service.
- Reading `DependentServices` from `Win32_Service`.

## Detection opportunities

- **Service changes.** System events 7045 (service installed) and 7040
  (start type changed), security event 4697 (service installed, with
  "Audit Security System Extension"), and registry changes to `ImagePath`
  under `HKLM\SYSTEM\CurrentControlSet\Services` (Sysmon event 13). A change
  to an existing service's `ImagePath` outside a software deployment is a
  strong signal.
- **Program and DLL writes.** File creation or modification of service
  programs and of DLLs in service directories by non-installer processes
  (Sysmon event 11, EDR file telemetry), and any new file named
  `Program.exe` in `C:\` or a short name in `C:\Program Files`.
- **Process ancestry.** `services.exe` starting a program from a
  user-writable path, or a service process starting `cmd.exe`,
  `powershell.exe` or network tools.
- **Image loads.** Sysmon event 7 for unsigned DLLs, or DLLs loaded from
  `PATH` directories, in SYSTEM services.
- **Service stop and start** by a non-administrative user (event 7036 with
  the surrounding process activity).

ATT&CK covers these as Windows Service (T1543.003), DLL (T1574.001),
Path Interception by Unquoted Path (T1574.009), Services File Permissions
Weakness (T1574.010) and Services Registry Permissions Weakness
(T1574.011).

## Mitigation

- Quote every service `ImagePath` that contains spaces. Many vendors fix
  this on request; the registry value can be corrected directly.
- Install software under `C:\Program Files`, whose default ACL does not let
  ordinary users write, and correct the ACLs of any custom installation
  directory.
- Keep service security descriptors at their defaults unless a delegated
  right is needed, and grant it to a specific group, never to Users or
  Authenticated Users.
- Keep the system `PATH` free of user-writable directories.
- For developers: load DLLs by full path, call `SetDefaultDllDirectories`,
  and use `LOAD_LIBRARY_SEARCH_SYSTEM32` for system DLLs.
- Run services under virtual accounts or group managed service accounts
  with only the rights they need, so a hijacked service yields less.
- Use application control to block executables and DLLs in user-writable
  locations.
