# Ollama + qwen3:8b (wslc container)

How to run [Ollama](https://ollama.com) with the `qwen3:8b` model in a container using **wslc** (the WSL Container CLI) on Windows.
Copy and paste the commands in order.

---

## 0. Requirements

| Item | Details |
|------|---------|
| OS | Windows 10/11 with WSL installed |
| wslc | `C:\Program Files\WSL\wslc.exe` (included with WSL) |
| Memory | 8GB minimum, 16GB or more recommended |
| Disk | At least 10GB free (the model is about 5.2GB) |
| Internet | The image and model are downloaded during the build |
| GPU (optional) | An NVIDIA GPU makes it faster. It also works on CPU only |

### Check that wslc is installed

Open **PowerShell** (search for "PowerShell" in the Start menu) and run:

```powershell
wslc version
```

If you see a version such as `wslc 3.0.5.0`, you are ready.
If you get an error like "not recognized as a command", update WSL to the latest version:

```powershell
wsl --update
```

---

## 1. Go to the project folder

Move to the folder that contains the `Dockerfile`.

```powershell
cd c:\home\apps\chatbot
```

Check that the `Dockerfile` is in the folder.

```powershell
dir
```

---

## 2. Build the image

```powershell
wslc build -t ollama-qwen3 .
```

- `-t ollama-qwen3`: the name of the image to create.
- The trailing `.`: means "use the Dockerfile in the current folder". **Don't leave it out.**
- The build downloads the model (about 5.2GB), so it can take **from a few minutes to tens of minutes** depending on your connection.

When the build finishes, check that the image exists.

```powershell
wslc images
```

If `ollama-qwen3` is in the list, the build succeeded.

> **To use a different model** (optional)
> You can set the model name at build time.
> ```powershell
> wslc build -t ollama-qwen3 --build-arg MODEL=qwen3:4b .
> ```

---

## 3. Run the container

Run **only one** of the commands below, depending on your machine.

**CPU only**

```powershell
wslc run -d --name ollama -p 0.0.0.0:11434:11434 ollama-qwen3
```

**With an NVIDIA GPU**

```powershell
wslc run -d --name ollama --gpus all -m 12G -p 0.0.0.0:11434:11434 ollama-qwen3
```

Options:

- `-d`: run in the background.
- `--name ollama`: name the container `ollama`.
- `-p 11434:11434`: make Ollama reachable on port 11434 in Windows.
- `--gpus all`: let the container use the GPU.

> To limit memory usage, add the `-m 12G` option.

Check that it is running.

```powershell
wslc list
```

---

## 4. Verify it works

### Option A. Chat directly inside the container

```powershell
wslc exec -it ollama ollama run qwen3:8b "Hello?"
```

To keep chatting interactively, run it without a prompt. Type `/bye` to exit.

```powershell
wslc exec -it ollama ollama run qwen3:8b
```

### Option B. Call the API from Windows

```powershell
Invoke-RestMethod http://localhost:11434/api/generate -Method Post -Body '{"model":"qwen3:8b","prompt":"Hello?","stream":false}' -ContentType 'application/json'
```

The model's answer is in the `response` field.

### Option C. Call the API from another server

The container listens on all interfaces through `OLLAMA_HOST=0.0.0.0:11434`.
Keep the port published on Windows as follows:

```powershell
wslc run -d --name ollama -p 0.0.0.0:11434:11434 ollama-qwen3
```

If the container is already running, remove it and run it again with the command above.

Open TCP port 11434 in Windows Firewall. Run this in an administrator PowerShell:

```powershell
New-NetFirewallRule `
  -DisplayName "Ollama 11434" `
  -Direction Inbound `
  -Protocol TCP `
  -LocalPort 11434 `
  -Action Allow `
  -Profile Domain,Private
```

Before running the command, open **PowerShell** from the Start menu, select
**Run as administrator**, and confirm the UAC prompt. If the command returns
`Access is denied` or `PermissionDenied`, the PowerShell session does not have
administrator privileges.

It can be useful to remove an older rule with the same name before recreating
it:

```powershell
Remove-NetFirewallRule -DisplayName "Ollama 11434" -ErrorAction SilentlyContinue
New-NetFirewallRule `
  -DisplayName "Ollama 11434" `
  -Direction Inbound `
  -Protocol TCP `
  -LocalPort 11434 `
  -Action Allow `
  -Profile Domain,Private
```
```

Use `-Profile Domain,Private,Public` only when the Windows network is deliberately configured as a public network and external access is required.

Find the Windows host IP address:

```powershell
ipconfig
```

First verify that port 11434 is listening and reachable from Windows:

```powershell
Test-NetConnection -ComputerName localhost -Port 11434
Invoke-RestMethod http://localhost:11434/api/tags
```

Verify the Windows Firewall rule:

```powershell
Get-NetFirewallRule -DisplayName "Ollama 11434" |
  Format-Table DisplayName, Enabled, Direction, Action
```

Then verify the API from the other server:

```bash
curl http://<Windows-IP>:11434/api/tags
```

For example, if the Windows host IP is `192.168.0.10`:

```text
http://192.168.0.10:11434
```

If it does not connect, check the following:

- `wslc list` shows that `ollama` is running.
- Windows Firewall allows inbound TCP port 11434.
- The Windows and other servers are allowed to communicate over the same network.
- A router, VPN, or enterprise firewall is not blocking port 11434.

> Ollama has no authentication enabled in this setup. Expose port 11434 only on a trusted network, ideally through a VPN or an authenticated reverse proxy.

---

## 5. Common commands

| Task | Command |
|------|---------|
| List running containers | `wslc list` |
| View logs | `wslc logs ollama` |
| Stop the container | `wslc stop ollama` |
| Start a stopped container | `wslc start ollama` |
| Delete the container | `wslc remove ollama` |
| Delete the image | `wslc rmi ollama-qwen3` |
| View resource usage | `wslc stats` |

> After deleting the container, start again from **step 3 (Run)**.
> If you also deleted the image, start again from **step 2 (Build)**.

---

## 6. Troubleshooting

**I get an error saying the name is already in use.**
A container with the same name already exists. Remove it and run again.

```powershell
wslc stop ollama
wslc remove ollama
```

**I can't connect to `localhost:11434`.**
- Run `wslc list` to check that the container is running.
- If you just started it, wait a few seconds and try again.
- Run `wslc logs ollama` to check for error messages.
- If another server cannot connect, follow **Option C. Call the API from another server** above.

**Responses are very slow.**
Running on CPU can be slow. If you have an NVIDIA GPU, run with the `--gpus all` option, or rebuild with a smaller model (`qwen3:4b`, `qwen3:1.7b`).

**I get an out-of-memory error.**
Close other programs or use a smaller model.

---

## Notes

- Mounting a volume (`-v`) at `/root/.ollama` hides the model that was pre-downloaded into the image. Don't mount a volume there with this setup.
- The current wslc (3.0.5.0) has no `compose` feature.
