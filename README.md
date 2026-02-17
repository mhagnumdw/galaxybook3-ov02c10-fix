# Galaxy Book3 IPU6 OV02C10 Sensor Driver Fix (Linux)

This repository contains a **fixed** version of Intel’s `ov02c10` sensor driver (used with the **Intel IPU6** camera stack) to make the **OmniVision OV02C10** camera work properly on **Samsung Galaxy Book3** laptops on Linux.

The original `ov02c10` driver was taken from Intel’s IPU6 out-of-tree drivers:
- https://github.com/intel/ipu6-drivers

My Galaxy Book3 ships with an OV02C10 module behind IPU6, but the **upstream driver was missing key pieces / assumptions didn’t match this laptop**, which caused the camera to fail to probe and/or behave incorrectly in userspace.

---

## What was broken

On Galaxy Book3 hardware, the OV02C10 camera is wired/configured differently than what the original driver assumes. The main issues fixed here are:

### 1) External clock mismatch (26 MHz vs 19.2 MHz)
- The original driver assumes a **19.2 MHz** MCLK (`OV02C10_MCLK 19200000`).
- On Galaxy Book3, firmware reports (and the platform actually uses) a **26 MHz** camera clock.
- Result: the sensor driver can **reject the hardware configuration** or fail during probe/init.

✅ Fix in this repo:
- Update `OV02C10_MCLK` to **26 MHz**
- Add/adjust clock validation logic to **accept both 19.2 MHz and 26 MHz** from firmware (`clock-frequency`)

### 2) Missing selection/crop reporting (important for libcamera)
A lot of modern userspace (especially **libcamera**) expects a camera sensor subdevice to correctly expose:
- native pixel array size
- crop bounds
- default crop / active area crop

The original file did **not** implement `get_selection()`, so userspace may not know the proper active imaging area.

✅ Fix in this repo:
- Define the OV02C10 pixel array vs active area:
  - Pixel array: **1928×1092**
  - Active: **1920×1080** (center crop)
- Implement `ov02c10_get_selection()`
- Hook it into pad ops with `.get_selection = ov02c10_get_selection`

### 3) Orientation/rotation metadata (ACPI/fwnode → V4L2 controls)
Some platforms provide orientation/rotation via firmware properties. If those aren’t exposed, the camera may appear rotated or mirrored in some apps.

✅ Fix in this repo:
- Parse fwnode properties (ACPI) via `v4l2_fwnode_device_parse()`
- Add fallback read-only controls:
  - `V4L2_CID_CAMERA_ORIENTATION`
  - `V4L2_CID_CAMERA_SENSOR_ROTATION`

---

## Supported hardware (what this was made for)

- **Laptop**: Samsung Galaxy Book3 (IPU6-based camera stack)
- **Sensor**: OmniVision **OV02C10**
- **Stack**: Intel **IPU6** + libcamera / PipeWire

It may work on other IPU6 laptops using OV02C10 with a 26 MHz clock, but this repo is specifically aimed at the Galaxy Book3 case.

---

## Requirements

These steps are written for **Fedora** (because that’s what I used). You need kernel headers + build tools + userspace camera stack:

```bash
sudo dnf install -y \
  "kernel-devel-$(uname -r)" \
  gcc make elfutils-libelf-devel \
  pipewire-v4l2 \
  pipewire-plugin-libcamera \
  libcamera-tools
```
Note: if you use Secure Boot, unsigned kernel modules may not load unless you sign them or disable Secure Boot.
## Installation (Fedora with Akmod)

This repository provides an `akmod` package for Fedora systems. This is the recommended way to install the driver, as it will automatically rebuild the module for new kernels.

### Prerequisites

You need to have the RPM Fusion repository enabled. If you don't have it, you can enable it with:

```bash
sudo dnf install -y https://download1.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm https://download1.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-$(rpm -E %fedora).noarch.rpm
```

You also need the build tools:

```bash
sudo dnf install -y akmods kernel-devel gcc make
```

### Build and Install

1.  **Download the repository**

    You can either clone this repository or download the source code as a zip file.

2.  **Build the RPMs**

    In the root of the repository, run the following command to build the `kmod` and `akmod` RPMs:

    ```bash
    rpmbuild -bb akmod-ov02c10.spec
    ```

    The RPMs will be created in `~/rpmbuild/RPMS/`.

3.  **Install the RPMs**

    Install the newly built RPMs:

    ```bash
    sudo dnf install -y ~/rpmbuild/RPMS/x86_64/kmod-ov02c10-*.rpm ~/rpmbuild/RPMS/x86_64/akmod-ov02c10-*.rpm
    ```

4.  **Reboot**

    After rebooting, the `ov02c10` module should be loaded automatically. You can verify this with:

    ```bash
    modinfo -n ov02c10
    ```

    It should point to a path under `/lib/modules/`.

    You can also check the kernel logs:

    ```bash
    dmesg | grep -i ov02c10
    ```

    You should not see any errors about an unsupported clock.

## Userspace: PipeWire vs V4L2 (why some apps work and others don’t)

Modern Linux desktops typically route camera access through **PipeWire** (especially for portals / sandboxing). That means:

### Apps that usually work directly with PipeWire
These typically work “normally” once the driver + libcamera pipeline is functional:

- **Firefox**
- **Chromium / Google Chrome / Microsoft Edge**
- **GNOME Web (Epiphany)**
- Many **Flatpak** apps that request camera access via **xdg-desktop-portal**

If your browser can’t see the camera, try restarting the user services:

```bash
systemctl --user restart pipewire wireplumber xdg-desktop-portal
systemctl --user restart xdg-desktop-portal-gnome 2>/dev/null || true
```
(Optional) enable them so they persist:
```bash
systemctl --user enable pipewire wireplumber xdg-desktop-portal
```
Apps that only support V4L2 (example: Discord)
Some apps don’t speak PipeWire/libcamera well and expect a classic /dev/video* V4L2 camera.
For these, you can use pw-v4l2.
Running Discord with pw-v4l2
```bash
pw-v4l2 -v Discord --disable-gpu --disable-gpu-sandbox
```
What this does:
pw-v4l2 launches the application with a V4L2 compatibility layer so the app sees a “V4L2 camera” even though the real camera is being produced through PipeWire/libcamera.
-v enables verbose output (useful for debugging).
--disable-gpu --disable-gpu-sandbox are common Electron flags that can reduce weird capture/render issues on some setups.
If you’re using Flatpak Discord, the command will differ (because Flatpak changes the runtime environment). In many cases, V4L2 bridging is harder inside Flatpak sandboxes.
libcameraify (optional experiment)
You can try libcameraify for apps that don’t behave well with PipeWire, but I personally had no luck with Discord using that approach.
If you want to try anyway:
Install/enable libcameraify (varies by distro)
Run:
```bash
libcameraify Discord
```
## Notes / maintenance
Kernel updates
Because this is an out-of-tree module, you must rebuild it after every kernel update.
If you want it to rebuild automatically, consider:
DKMS packaging (recommended long-term)
A simple rebuild script
Fedora-specific approaches (akmods style packaging)
## Credits
Original baseline driver: Intel IPU6 out-of-tree drivers
https://github.com/intel/ipu6-drivers
Fixes/patches in this repo: adapted for Galaxy Book3 + OV02C10 behavior (26 MHz clock + proper selection/crop + orientation controls)
