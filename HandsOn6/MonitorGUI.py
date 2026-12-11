"""
Hands-On 6 - Smart Home Monitor GUI (PyQt5 + MQTT).

Based on the course GUI template (Connection / Publish / Subscribe docks).
My addition (the TODO) is an automatic temperature-alarm controller:

  * listens to the DHT emulator ("Temperature: x Humidity: y")
  * temperature >  ALARM ON threshold  (default 30.0 °C):
        - sends a JSON ON command to the RELAY (cooling)  - once per alarm
        - shows a popup alarm (via a Qt signal - safe across threads)
  * temperature <  ALARM OFF threshold (default 28.0 °C):
        - alarm cleared, RELAY OFF command sent
    The 2 °C gap (hysteresis) prevents the relay from flapping and the user
    from being spammed with a popup on every message.

Run:
    python DHT.py      (connect; raise "Heat offset" to ~9 °C to heat the room)
    python RELAY.py    (connect)
    python MonitorGUI.py   -> Connect -> Subscribe
"""
import json
import os
import random
import re
import sys
from datetime import datetime

import paho.mqtt.client as mqtt
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from mqtt_init import *

# Creating Client name - should be unique
global clientname
r = random.randrange(1, 100000)
clientname = "IOT_IG_Monitor-" + str(r)

DHT_PATTERN = re.compile(r"Temperature:\s*(-?\d+(?:\.\d+)?)\s+Humidity:\s*(-?\d+(?:\.\d+)?)")


class Mqtt_client:

    def __init__(self):
        self.broker = ''
        self.port = ''
        self.clientname = ''
        self.username = ''
        self.password = ''
        self.on_connected_to_form = ''
        self.on_message_to_form = None  # set by MainWindow (Qt signal emitter)

    def set_on_connected_to_form(self, on_connected_to_form):
        self.on_connected_to_form = on_connected_to_form

    def set_broker(self, value):
        self.broker = value

    def set_port(self, value):
        self.port = value

    def set_clientName(self, value):
        self.clientname = value

    def set_username(self, value):
        self.username = value

    def set_password(self, value):
        self.password = value

    def on_log(self, client, userdata, level, buf):
        print("log: " + buf)

    def on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            print("connected OK")
            self.on_connected_to_form()
        else:
            print("Bad connection Returned code=", rc)

    def on_disconnect(self, client, userdata, flags, rc=0, properties=None):
        print("DisConnected result code " + str(rc))

    def on_message(self, client, userdata, msg):
        # runs in the paho network thread -> hand the data to the Qt thread via a signal
        topic = msg.topic
        m_decode = str(msg.payload.decode("utf-8", "ignore"))
        print("<- " + m_decode)
        if self.on_message_to_form:
            self.on_message_to_form(topic, m_decode)

    def connect_to(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=self.clientname, clean_session=True)
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        # self.client.on_log = self.on_log   (too noisy for the demo)
        self.client.on_message = self.on_message
        self.client.username_pw_set(self.username, self.password)
        print("Connecting to broker ", self.broker)
        self.client.connect(self.broker, self.port)

    def disconnect_from(self):
        self.client.disconnect()

    def start_listening(self):
        self.client.loop_start()

    def stop_listening(self):
        self.client.loop_stop()

    def subscribe_to(self, topic):
        self.client.subscribe(topic)

    def publish_to(self, topic, message):
        self.client.publish(topic, message)


class ConnectionDock(QDockWidget):
    """Connection settings (course template)"""

    def __init__(self, mc):
        QDockWidget.__init__(self)
        self.mc = mc
        self.mc.set_on_connected_to_form(self.on_connected)

        self.eHostInput = QLineEdit(broker_ip)
        self.ePort = QLineEdit(str(broker_port))
        self.ePort.setValidator(QIntValidator())
        self.eClientID = QLineEdit(clientname)
        self.eUserName = QLineEdit(username)
        self.ePassword = QLineEdit(password)
        self.ePassword.setEchoMode(QLineEdit.Password)
        self.eKeepAlive = QLineEdit("60")
        self.eCleanSession = QCheckBox()
        self.eCleanSession.setChecked(True)

        self.eConnectbtn = QPushButton("Connect", self)
        self.eConnectbtn.setToolTip("click me to connect")
        self.eConnectbtn.clicked.connect(self.on_button_connect_click)
        self.eConnectbtn.setStyleSheet("background-color: red")

        formLayot = QFormLayout()
        formLayot.addRow("Host", self.eHostInput)
        formLayot.addRow("Port", self.ePort)
        formLayot.addRow("Client ID", self.eClientID)
        formLayot.addRow("User Name", self.eUserName)
        formLayot.addRow("Password", self.ePassword)
        formLayot.addRow("Keep Alive", self.eKeepAlive)
        formLayot.addRow("Clean Session", self.eCleanSession)
        formLayot.addRow("", self.eConnectbtn)

        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Connect")

    def on_connected(self):
        self.eConnectbtn.setStyleSheet("background-color: green")

    def on_button_connect_click(self):
        self.mc.set_broker(self.eHostInput.text())
        self.mc.set_port(int(self.ePort.text()))
        self.mc.set_clientName(self.eClientID.text())
        self.mc.set_username(self.eUserName.text())
        self.mc.set_password(self.ePassword.text())
        self.mc.connect_to()
        self.mc.start_listening()


class PublishDock(QDockWidget):
    """Publisher (course template)"""

    def __init__(self, mc):
        QDockWidget.__init__(self)
        self.mc = mc
        self.ePublisherTopic = QLineEdit(RELAY_TOPIC)
        self.eMessageBox = QPlainTextEdit(json.dumps(relay_command(True)))
        self.ePublishButton = QPushButton("Publish", self)
        self.ePublishButton.clicked.connect(self.on_button_publish_click)

        formLayot = QFormLayout()
        formLayot.addRow("Topic", self.ePublisherTopic)
        formLayot.addRow("Message", self.eMessageBox)
        formLayot.addRow("", self.ePublishButton)
        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Publish")

    def on_button_publish_click(self):
        self.mc.publish_to(self.ePublisherTopic.text(), self.eMessageBox.toPlainText())
        self.ePublishButton.setStyleSheet("background-color: yellow")


class SubscribeDock(QDockWidget):
    """Subscriber (course template)"""

    def __init__(self, mc):
        QDockWidget.__init__(self)
        self.mc = mc
        self.eSubscribeTopic = QLineEdit(DHT_TOPIC)
        self.eRecMess = QTextEdit()
        self.eRecMess.setReadOnly(True)
        self.eSubscribeButton = QPushButton("Subscribe", self)
        self.eSubscribeButton.clicked.connect(self.on_button_subscribe_click)

        formLayot = QFormLayout()
        formLayot.addRow("Topic", self.eSubscribeTopic)
        formLayot.addRow("Received", self.eRecMess)
        formLayot.addRow("", self.eSubscribeButton)
        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Subscribe")

    def on_button_subscribe_click(self):
        self.mc.subscribe_to(self.eSubscribeTopic.text())
        self.eSubscribeButton.setStyleSheet("background-color: yellow")

    def update_mess_win(self, text):
        self.eRecMess.append(text)


# ===================================================================== my addition
class AlarmDock(QDockWidget):
    """Temperature alarm controller: thresholds, live status and event log."""

    def __init__(self, mc):
        QDockWidget.__init__(self)
        self.mc = mc
        self.alarm_active = False

        self.eOnThreshold = QDoubleSpinBox()
        self.eOnThreshold.setRange(-20, 80)
        self.eOnThreshold.setValue(float(os.getenv("ALARM_ON", "30.0")))
        self.eOnThreshold.setSuffix(" °C")
        self.eOffThreshold = QDoubleSpinBox()
        self.eOffThreshold.setRange(-20, 80)
        self.eOffThreshold.setValue(float(os.getenv("ALARM_OFF", "28.0")))
        self.eOffThreshold.setSuffix(" °C")

        self.lTemp = QLabel("--")
        self.lHum = QLabel("--")
        self.lState = QLabel()
        self.lRelay = QLabel()
        for lbl in (self.lTemp, self.lHum):
            lbl.setStyleSheet("font-size: 16px; font-weight: bold")
        self.eLog = QPlainTextEdit()
        self.eLog.setReadOnly(True)
        self.eLog.setMaximumHeight(110)

        formLayot = QFormLayout()
        formLayot.addRow("Alarm ON  above", self.eOnThreshold)
        formLayot.addRow("Alarm OFF below", self.eOffThreshold)
        formLayot.addRow("Temperature", self.lTemp)
        formLayot.addRow("Humidity", self.lHum)
        formLayot.addRow("Alarm", self.lState)
        formLayot.addRow("Cooling relay", self.lRelay)
        formLayot.addRow("Events", self.eLog)
        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Temperature Alarm")
        self.set_alarm_view(False)

    def log(self, text):
        line = f"{datetime.now().strftime('%H:%M:%S')}  {text}"
        print(line)
        self.eLog.appendPlainText(line)

    def set_alarm_view(self, active):
        self.lState.setText("ACTIVE" if active else "normal")
        self.lState.setStyleSheet(f"padding:3px; color:white; font-weight:bold; "
                                  f"background-color: {'#d32f2f' if active else '#2e7d32'}")
        self.lRelay.setText("ON (cooling)" if active else "OFF")
        self.lRelay.setStyleSheet(f"padding:3px; font-weight:bold; "
                                  f"background-color: {'#ef9a9a' if active else '#cfd8dc'}")

    def send_relay(self, on):
        payload = json.dumps(relay_command(on))
        self.mc.publish_to(RELAY_TOPIC, payload)
        self.log(f"RELAY {'ON' if on else 'OFF'} -> {RELAY_TOPIC}")

    def handle_dht(self, text):
        """Returns the temperature when a NEW alarm starts, otherwise None."""
        match = DHT_PATTERN.search(text)
        if not match:
            return None
        temp, hum = float(match.group(1)), float(match.group(2))
        self.lTemp.setText(f"{temp:.1f} °C")
        self.lHum.setText(f"{hum:.1f} %")
        self.lTemp.setStyleSheet("font-size:16px; font-weight:bold; color:"
                                 + ("#d32f2f" if temp > self.eOnThreshold.value() else "#000"))

        if not self.alarm_active and temp > self.eOnThreshold.value():
            self.alarm_active = True
            self.log(f"ALARM! temperature {temp:.1f} °C > {self.eOnThreshold.value():.1f} °C")
            self.send_relay(True)
            self.set_alarm_view(True)
            return temp
        if self.alarm_active and temp < self.eOffThreshold.value():
            self.alarm_active = False
            self.log(f"Back to normal: {temp:.1f} °C < {self.eOffThreshold.value():.1f} °C")
            self.send_relay(False)
            self.set_alarm_view(False)
        return None
# =====================================================================


class MainWindow(QMainWindow):
    message_signal = pyqtSignal(str, str)  # (topic, payload) from the MQTT thread
    alarm_signal = pyqtSignal(float)

    def __init__(self, parent=None):
        QMainWindow.__init__(self, parent)
        self.mc = Mqtt_client()
        self.mc.on_message_to_form = self.message_signal.emit

        self.setUnifiedTitleAndToolBarOnMac(True)
        self.setGeometry(360, 60, 900, 640)
        self.setWindowTitle('Monitor GUI - Ido Goldman')

        self.connectionDock = ConnectionDock(self.mc)
        self.publishDock = PublishDock(self.mc)
        self.subscribeDock = SubscribeDock(self.mc)
        self.alarmDock = AlarmDock(self.mc)

        self.addDockWidget(Qt.LeftDockWidgetArea, self.connectionDock)
        self.addDockWidget(Qt.RightDockWidgetArea, self.alarmDock)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.subscribeDock)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.publishDock)

        self.message_signal.connect(self.on_mqtt_message)
        self.alarm_signal.connect(self.show_alarm_popup)
        self.popup = None

    def on_mqtt_message(self, topic, text):
        self.subscribeDock.update_mess_win(text)
        if topic == self.subscribeDock.eSubscribeTopic.text() or "Temperature:" in text:
            new_alarm_temp = self.alarmDock.handle_dht(text)
            if new_alarm_temp is not None:
                self.alarm_signal.emit(new_alarm_temp)

    def show_alarm_popup(self, temp):
        # non-modal, so MQTT messages keep being processed while it is open
        self.popup = QMessageBox(self)
        self.popup.setIcon(QMessageBox.Critical)
        self.popup.setWindowTitle("TEMPERATURE ALARM")
        self.popup.setText(f"Temperature reached {temp:.1f} °C!\n"
                           f"Cooling system (RELAY) was switched ON automatically.")
        self.popup.setModal(False)
        self.popup.show()


app = QApplication(sys.argv)
mainwin = MainWindow()
mainwin.show()
if os.getenv("AUTOCONNECT"):
    QTimer.singleShot(300, mainwin.connectionDock.on_button_connect_click)
    QTimer.singleShot(1200, mainwin.subscribeDock.on_button_subscribe_click)
app.exec_()
