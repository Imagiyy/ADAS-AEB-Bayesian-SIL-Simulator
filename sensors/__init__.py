# sensors/__init__.py
"""Sensors package — one module per physical sensor on the co-processor BOM."""

from sensors.radar import RadarSensor
from sensors.lidar import LidarArraySensor
from sensors.imu import ImuSensor
from sensors.encoder import EncoderSensor
from sensors.gps import GpsSensor
from sensors.camera import CameraContextSensor
from sensors.v2v import V2vReceiver
