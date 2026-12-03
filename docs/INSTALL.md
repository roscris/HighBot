# ROS 2 Humble Installation & Hardware Operation Guide

## 1. Target Environment

HighBot's closed-loop control stack runs on **ROS 2 Humble Hawksbill** (Ubuntu 22.04 LTS on Raspberry Pi 4B for hardware GPIO control; browser UI accessible from any desktop/laptop on the local network). Note that offline numerical reproduction (`analysis/analyze_highbot.py`) requires only Python 3.10+ and does **not** require ROS 2 or Raspberry Pi hardware.

Install ROS 2 Humble following the [official Ubuntu Debian installation guide](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debians.html), then install the required ROS 2 and system packages:

```bash
sudo apt update
sudo apt install -y \
  python3-colcon-common-extensions \
  python3-rosdep \
  python3-numpy \
  python3-opencv \
  python3-setuptools \
  v4l-utils \
  ros-humble-cv-bridge \
  ros-humble-rosbridge-server \
  ros-humble-web-video-server

# On the Raspberry Pi 4B controller only (for hardware GPIO actuation):
sudo apt install -y python3-rpi.gpio

source /opt/ros/humble/setup.bash
```

Use the system Python environment compatible with ROS 2 Humble Debian packages rather than an isolated Conda environment. By default, `camera_node` uses UVC/V4L2 + OpenCV (`1280 × 720` MJPG).

---

## 2. Building the Workspace

From the root of this repository:

```bash
mkdir -p "$HOME/highbot_ws/src"
cp -a software/ivts_core "$HOME/highbot_ws/src/"
cd "$HOME/highbot_ws"
# Run `sudo rosdep init` once if rosdep has not yet been initialized on the host
rosdep update
rosdep install --from-paths src --ignore-src --rosdistro humble -r -y
colcon build --symlink-install --packages-select ivts_core
source install/setup.bash
ros2 launch ivts_core ivts_launch.py --show-args
```

The `ivts_core` package installs five ROS 2 executables (`camera_node`, `image_processor`, `pump_driver`, `conveyor_driver`, `coordinator`) together with the pre-bundled standalone web interface (`index.html`), so Node.js is not required on the Raspberry Pi.

---

## 3. Pre-Run Hardware Verification & Launch

1. **Electrical Wiring:** Connect the L9110S pump driver (`BCM 23`) and ULN2003 stepper driver (`BCM 17, 27, 22, 10`) with a shared electrical ground as shown in `hardware/diagrams/figure4_electrical_schematic.svg`.
2. **Hardware Safety Interlocks:** By default, `ivts_launch.py` sets `pump_polarity_verified`, `pump_hardware_bias_verified`, and `stage_direction_calibrated` to `false` so unverified hardware cannot actuate unexpectedly. Verify active-level polarity, power-off bias, and stage travel direction on your physical assembly before setting these flags to `true`.
3. **Interactive Calibration:** Open the browser interface (`http://<controller-ip>:8000`), teach and save the four vial-holder coordinates, prime the dispensing line, verify that the `181 × 121` ROI aligns with the lower portion of the vial in the fixed station, and perform volumetric flow calibration with the working reagent solution. Calibration data are stored locally under `~/.config/highbot/`.
4. **Launch with Manuscript Operating Parameters (`100 Hz` PWM, `19%` duty cycle, `120 s` stir-hold):**

```bash
ros2 launch ivts_core ivts_launch.py \
  pump_polarity_verified:=true \
  pump_hardware_bias_verified:=true \
  stage_direction_calibrated:=true \
  stage_direction_sign:=-1 \
  titration_duty_percent:=19.0 \
  post_titrate_s:=120.0 \
  figure_export_enabled:=true \
  figure_export_max_seconds:=1860.0 \
  figure_export_max_mb:=4096 \
  figure_export_max_frames:=60000
```

Set `allow_pump_maintenance:=true` when performing manual hold-to-prime fluidic maintenance in the Service tab. Services bind to ports `8000` (web UI), `9090` (`rosbridge_server`), and `8080` (`web_video_server`), and should be operated on a trusted laboratory network.

---

## 4. Rebuilding the Web Interface & Running Software Unit Tests

To modify or rebuild the web interface from source (requires Node.js 22+):

```bash
cd software/ivts_core/web_source
npm ci
npm run bundle
npm run build
npm test
```

To run the offline Python unit test suite (requires `numpy` and `opencv-python`, uses synthetic images and mock ROS interfaces without hardware actuation):

```bash
python tools/run_unit_tests.py
```
