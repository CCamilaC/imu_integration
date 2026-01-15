import rclpy                 # Biblioteca do ROS2 em Python
from rclpy.node import Node  # Base para criar nós
from std_msgs.msg import Float32MultiArray  # Tipo de mensagem para enviar
import serial                # Biblioteca para ler porta serial

class IMUNode(Node):
    def __init__(self):
        super().__init__('imu_node')

        # Publisher do ROS2
        self.publisher_ = self.create_publisher(
            Float32MultiArray,  # tipo de mensagem
            'Position_imu',      # nome do tópico
            10                   # QoS
        )

        # Abre a porta serial (onde o Arduino está conectado)
        self.ser = serial.Serial('/dev/ttyACM0', 115200, timeout=1)

        # Timer ROS2 → chama a função read_serial a cada 0.01s (100 Hz)
        self.timer = self.create_timer(0.01, self.read_serial)

        self.get_logger().info("IMU BNO055 node started.")

    def read_serial(self):
        try:
            line = self.ser.readline().decode().strip()
            if not line:
                return

            # Dados enviados pelo Arduino → "w,x,y,z"
            parts = line.split(",")

            if len(parts) != 4:
                return

            w, x, y, z = map(float, parts)

            msg = Float32MultiArray()
            msg.data = [w, x, y, z]

            self.publisher_.publish(msg)

        except Exception as e:
            self.get_logger().warn(f"Error: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = IMUNode()

    try:
        rclpy.spin(node)  # Mantém o nó rodando
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
