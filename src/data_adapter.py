"""
数据适配层抽象
支持从 MQTT/Modbus 格式读取真实传感器数据（预留接口，当前用模拟数据）
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import pandas as pd
from datetime import datetime


@dataclass
class DataSourceMetadata:
    """数据源元数据"""
    source_type: str  # 'simulated', 'mqtt', 'modbus'
    sensor_count: int
    time_range: tuple  # (start_time, end_time)
    fields: List[str]
    extra: Dict[str, Any] = None


class DataSource(ABC):
    """数据源抽象基类"""

    @abstractmethod
    def load(self, **kwargs) -> pd.DataFrame:
        """加载数据"""
        pass

    @abstractmethod
    def validate(self) -> bool:
        """验证数据完整性"""
        pass

    @abstractmethod
    def get_metadata(self) -> DataSourceMetadata:
        """获取数据源元数据"""
        pass


class SimulatedSource(DataSource):
    """模拟数据源（复用现有模拟器）"""

    def __init__(self, simulator=None):
        """
        初始化模拟数据源

        Args:
            simulator: TemperatureSimulator 实例
        """
        from data_simulator import TemperatureSimulator
        self.simulator = simulator if simulator else TemperatureSimulator()
        self._metadata: Optional[DataSourceMetadata] = None

    def load(self, **kwargs) -> pd.DataFrame:
        """
        加载模拟数据

        Args:
            days: 天数
            sensors: 传感器配置
            include_drift: 是否注入漂移
            include_fault: 是否注入故障

        Returns:
            DataFrame with columns: timestamp, sensor_id, temperature, water_type
        """
        df = self.simulator.generate_readings(**kwargs)
        self._update_metadata(df)
        return df

    def _update_metadata(self, df: pd.DataFrame):
        """更新元数据"""
        self._metadata = DataSourceMetadata(
            source_type='simulated',
            sensor_count=df['sensor_id'].nunique(),
            time_range=(df['timestamp'].min(), df['timestamp'].max()),
            fields=list(df.columns),
            extra={
                'total_records': len(df),
                'water_types': df['water_type'].unique().tolist() if 'water_type' in df.columns else [],
            }
        )

    def validate(self) -> bool:
        """验证数据完整性"""
        if self._metadata is None:
            return False
        return self._metadata.sensor_count > 0

    def get_metadata(self) -> DataSourceMetadata:
        """获取元数据"""
        return self._metadata


class MQTTBrokerConfig:
    """MQTT Broker 配置"""
    def __init__(self, host: str, port: int, topic: str, username: str = None, password: str = None):
        self.host = host
        self.port = port
        self.topic = topic
        self.username = username
        self.password = password


class MQTTBrokerSource(DataSource):
    """
    MQTT 数据源（预留接口）

    用法示例（待实现）：
    ```python
    config = MQTTBrokerConfig(host='192.168.1.100', port=1883, topic='sensors/temperature')
    source = MQTTBrokerSource(config)
    df = source.load()
    ```
    """

    def __init__(self, config: MQTTBrokerConfig):
        """
        初始化 MQTT 数据源

        Args:
            config: MQTTBrokerConfig 实例
        """
        self.config = config
        self._metadata: Optional[DataSourceMetadata] = None

    def load(self, **kwargs) -> pd.DataFrame:
        """
        从 MQTT Broker 加载数据

        TODO: 实现真实的 MQTT 客户端连接和数据读取

        Returns:
            DataFrame with columns: timestamp, sensor_id, temperature
        """
        # TODO: 实现真实的 MQTT 连接
        # 伪代码：
        # import paho.mqtt.client as mqtt
        # client = mqtt.Client()
        # client.connect(self.config.host, self.config.port)
        # messages = client.subscribe(self.config.topic)
        # 解析消息并转换为 DataFrame

        raise NotImplementedError(
            "MQTT 数据源尚未实现。请配置 MQTT Broker 并实现以下内容：\n"
            "1. 安装 paho-mqtt: pip install paho-mqtt\n"
            "2. 实现 MQTT 消息订阅逻辑\n"
            "3. 将消息解析为 DataFrame\n"
            "参考: https://pypi.org/project/paho-mqtt/"
        )

    def validate(self) -> bool:
        """验证 MQTT 连接"""
        # TODO: 实现真实的连接验证
        return False

    def get_metadata(self) -> DataSourceMetadata:
        """获取元数据"""
        return DataSourceMetadata(
            source_type='mqtt',
            sensor_count=0,
            time_range=(datetime.now(), datetime.now()),
            fields=['timestamp', 'sensor_id', 'temperature'],
            extra={'config': {
                'host': self.config.host,
                'port': self.config.port,
                'topic': self.config.topic,
            }}
        )


class ModbusRTUConfig:
    """Modbus RTU 配置"""
    def __init__(self, port: str, baudrate: int, slave_id: int):
        self.port = port
        self.baudrate = baudrate
        self.slave_id = slave_id


class ModbusSource(DataSource):
    """
    Modbus RTU 数据源（预留接口）

    用法示例（待实现）：
    ```python
    config = ModbusRTUConfig(port='/dev/ttyUSB0', baudrate=9600, slave_id=1)
    source = ModbusSource(config)
    df = source.load()
    ```
    """

    def __init__(self, config: ModbusRTUConfig):
        """
        初始化 Modbus 数据源

        Args:
            config: ModbusRTUConfig 实例
        """
        self.config = config
        self._metadata: Optional[DataSourceMetadata] = None

    def load(self, **kwargs) -> pd.DataFrame:
        """
        从 Modbus RTU 设备加载数据

        TODO: 实现真实的 Modbus 连接和数据读取

        Returns:
            DataFrame with columns: timestamp, sensor_id, temperature
        """
        # TODO: 实现真实的 Modbus 连接
        # 伪代码：
        # from pymodbus.client import ModbusSerialClient
        # client = ModbusSerialClient(self.config.port, baudrate=self.config.baudrate)
        # result = client.read_input_registers(address=0, count=2, slave=self.config.slave_id)
        # 解析寄存器数据并转换为 DataFrame

        raise NotImplementedError(
            "Modbus 数据源尚未实现。请配置 Modbus RTU 设备并实现以下内容：\n"
            "1. 安装 pymodbus: pip install pymodbus\n"
            "2. 实现 Modbus 寄存器读取逻辑\n"
            "3. 将寄存器数据解析为 DataFrame\n"
            "参考: https://pypi.org/project/pymodbus/"
        )

    def validate(self) -> bool:
        """验证 Modbus 连接"""
        # TODO: 实现真实的连接验证
        return False

    def get_metadata(self) -> DataSourceMetadata:
        """获取元数据"""
        return DataSourceMetadata(
            source_type='modbus',
            sensor_count=0,
            time_range=(datetime.now(), datetime.now()),
            fields=['timestamp', 'sensor_id', 'temperature'],
            extra={'config': {
                'port': self.config.port,
                'baudrate': self.config.baudrate,
                'slave_id': self.config.slave_id,
            }}
        )


class DataSourceFactory:
    """数据源工厂"""

    _sources = {
        'simulated': SimulatedSource,
        'mqtt': MQTTBrokerSource,
        'modbus': ModbusSource,
    }

    @classmethod
    def create(cls, source_type: str, **config) -> DataSource:
        """
        创建数据源

        Args:
            source_type: 数据源类型 ('simulated', 'mqtt', 'modbus')
            **config: 数据源配置参数

        Returns:
            DataSource 实例
        """
        if source_type not in cls._sources:
            raise ValueError(f"Unknown source type: {source_type}. Available: {list(cls._sources.keys())}")

        source_class = cls._sources[source_type]

        if source_type == 'simulated':
            return source_class(config.get('simulator'))
        elif source_type == 'mqtt':
            mqtt_config = MQTTBrokerConfig(**config)
            return source_class(mqtt_config)
        elif source_type == 'modbus':
            modbus_config = ModbusRTUConfig(**config)
            return source_class(modbus_config)

    @classmethod
    def list_types(cls) -> List[str]:
        """列出所有支持的数据源类型"""
        return list(cls._sources.keys())


def main():
    """命令行演示"""
    print("数据适配层抽象")
    print("=" * 50)

    # 列出支持的数据源类型
    print(f"支持的数据源类型: {DataSourceFactory.list_types()}")

    # 使用模拟数据源
    print("\n使用模拟数据源:")
    source = DataSourceFactory.create('simulated')
    df = source.load(days=1, sensors=[('HW_001', 'hot'), ('CW_001', 'cold')])
    print(f"  加载了 {len(df)} 条记录")
    print(f"  元数据: {source.get_metadata()}")

    # 尝试使用 MQTT 数据源（会抛出 NotImplementedError）
    print("\n尝试 MQTT 数据源:")
    try:
        mqtt_source = DataSourceFactory.create('mqtt', host='localhost', port=1883, topic='sensors/#')
        mqtt_source.load()
    except NotImplementedError as e:
        print(f"  {e}")


if __name__ == "__main__":
    main()