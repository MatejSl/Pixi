from flask import Flask, render_template, jsonify, Response
from picarx import Picarx
from picamera2 import Picamera2
import socket
import cv2
import time

app = Flask(__name__)
car = Picarx()

# Globálny stav
shift = "Neutral"
power = 0
direction = 0
differential = 30
cam_pan = 0
cam_tilt = 0


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        return s.getsockname()[0]
    except Exception:
        return '127.0.0.1'
    finally:
        s.close()


def move():
    inner_wheel_power = max(power - differential, 0)
    if shift == "Drive":
        if direction > 0:
            car.set_motor_speed(1, power)
            car.set_motor_speed(2, -inner_wheel_power)
        elif direction < 0:
            car.set_motor_speed(1, inner_wheel_power)
            car.set_motor_speed(2, -power)
        else:
            car.forward(power)
    elif shift == "Reverse":
        if direction > 0:
            car.set_motor_speed(1, -power)
            car.set_motor_speed(2, inner_wheel_power)
        elif direction < 0:
            car.set_motor_speed(1, -inner_wheel_power)
            car.set_motor_speed(2, power)
        else:
            car.backward(power)
    elif shift == "Neutral":
        car.stop()

picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (1280, 720), "format": "RGB888"},
    raw=None,
    buffer_count=2,
    controls={"NoiseReductionMode": 2}
)
picam2.configure(config)
picam2.set_controls({"FrameRate": 45, "ExposureTime": 16000, "AnalogueGain": 6.0, "Brightness": 0.15})
picam2.start()
time.sleep(1)

def generate_frames():
    while True:
        frame = picam2.capture_array()

        ret, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 50])
        if not ret:
            continue

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/video')
def video():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/')
def home():
    return render_template('MainPage.html')

@app.route('/control')
def index():
    return render_template(
        'Keyboard.html',
        shift=shift,
        power=power,
        direction=direction,
        cam_pan=cam_pan,
        cam_tilt=cam_tilt,
        ip=get_local_ip()
    )

@app.route('/cmd/<cmd>')
def cmd_route(cmd):
    global shift, power, direction, cam_pan, cam_tilt

# Pohyb
    if cmd == "w":
        shift = "Drive"
        move()
    elif cmd == "s":
        shift = "Reverse"
        move()
    elif cmd == "a":
        direction = max(direction - 10, -30)
        car.set_dir_servo_angle(direction)
        move()
    elif cmd == "d":
        direction = min(direction + 10, 30)
        car.set_dir_servo_angle(direction)
        move()
    elif cmd == "q":
        power = min(power + 20, 100)
        move()
    elif cmd == "e":
        power = max(power - 20, 0)
        move()
    elif cmd == "f":
        shift = "Neutral"
        car.stop()

    # Kamera
    elif cmd == "i":
        cam_tilt = min(cam_tilt + 10, 50)
        car.set_cam_tilt_angle(cam_tilt)
    elif cmd == "k":
        cam_tilt = max(cam_tilt - 10, -30)
        car.set_cam_tilt_angle(cam_tilt)
    elif cmd == "j":
        cam_pan = max(cam_pan - 10, -60)
        car.set_cam_pan_angle(cam_pan)
    elif cmd == "l":
        cam_pan = min(cam_pan + 10, 60)
        car.set_cam_pan_angle(cam_pan)

    return jsonify({
        'ok': True,
        'shift': shift,
        'power': power,
        'direction': direction,
        'cam_pan': cam_pan,
        'cam_tilt': cam_tilt,
    })

if __name__ == '__main__':
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)

    finally:
        car.set_cam_tilt_angle(0)
        car.set_cam_pan_angle(0)
        car.set_dir_servo_angle(0)
        car.stop()
        picam2.stop()
        time.sleep(0.2)