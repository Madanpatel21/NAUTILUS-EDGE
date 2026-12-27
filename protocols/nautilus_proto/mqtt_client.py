"""Optional real-MQTT adapter (paho-mqtt). Used in deployment when a broker (Mosquitto compose service)
is reachable; the in-process broker sim remains the default for offline development."""
from __future__ import annotations
import json
def topic_for(gateway_id:str, device:str)->str:
    return f"nautilus/edge/{gateway_id}/{device}/telemetry"
def build_message(gateway_id:str, device:str, payload:dict)->tuple[str,bytes,int]:
    return topic_for(gateway_id,device), json.dumps(payload).encode(), 1  # QoS 1
def publish(host:str, gateway_id:str, device:str, payload:dict, port=1883, timeout=5)->bool:
    try:
        import paho.mqtt.client as mqtt
    except ImportError as e:
        raise RuntimeError("paho-mqtt not installed: pip install paho-mqtt") from e
    topic,msg,qos=build_message(gateway_id,device,payload)
    c=mqtt.Client(client_id=f"nautilus-{gateway_id}")
    c.connect(host,port,timeout); c.loop_start()
    info=c.publish(topic,msg,qos=qos); info.wait_for_publish(timeout)
    c.loop_stop(); c.disconnect()
    return bool(info.is_published())
