import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster
import serial
import time


class IMUNode(Node):
    def __init__(self):
        super().__init__('imu_node')

        # Publisher usando sensor_msgs/Imu
        self.publisher_ = self.create_publisher(
            Imu,
            'sensor_msgs/Imu',
            10
        )

        # TF broadcaster
        self.tf_broadcaster = TransformBroadcaster(self)

        # Serial
        self.ser = serial.Serial('/dev/ttyACM1', 115200, timeout=1) # -> write the port here!!!
        time.sleep(2)
        self.ser.reset_input_buffer()

        # Envia um TF inicial dummy para garantir que imu_link exista
        self.send_initial_tf()

        # Timer 100 Hz
        self.timer = self.create_timer(0.01, self.read_serial)
        self.get_logger().info("IMU BNO055 node started.")

    def send_initial_tf(self): # The IMU (imu_link) is located in the exact same place and orientation as the robot (base_link), we need to change it later!
        """Envia um transform inicial para RViz"""
        t = TransformStamped()
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = "base_link"       # frame pai do robô
        t.child_frame_id = "imu_link"         # frame da IMU
        t.transform.translation.x = 0.0
        t.transform.translation.y = 0.0
        t.transform.translation.z = 0.0
        t.transform.rotation.w = 1.0
        t.transform.rotation.x = 0.0
        t.transform.rotation.y = 0.0
        t.transform.rotation.z = 0.0
        self.tf_broadcaster.sendTransform(t)

    def read_serial(self):
        try:
            while self.ser.in_waiting:
                line = self.ser.readline().decode(errors='ignore').strip()
                if not line:
                    continue

                parts = line.split(",")
                if len(parts) != 10:
                    continue

                try:
                    data = [float(v) for v in parts]
                except ValueError:
                    continue

                # unpack
                x, y, z, w, gx, gy, gz, ax, ay, az = data

                # Ignora quaternions inválidos (todos zeros)
                if w == 0.0 and x == 0.0 and y == 0.0 and z == 0.0:
                    continue

                # ---- PUBLICAÇÃO IMU ----
                msg = Imu()
                msg.header.stamp = self.get_clock().now().to_msg()
                msg.header.frame_id = "imu_link"

                msg.orientation.w = w
                msg.orientation.x = x
                msg.orientation.y = y
                msg.orientation.z = z

                msg.angular_velocity.x = gx
                msg.angular_velocity.y = gy
                msg.angular_velocity.z = gz

                msg.linear_acceleration.x = ax
                msg.linear_acceleration.y = ay
                msg.linear_acceleration.z = az

                # Covariâncias opcionais
                msg.orientation_covariance[0] = -1.0
                msg.angular_velocity_covariance[0] = -1.0
                msg.linear_acceleration_covariance[0] = -1.0

                self.publisher_.publish(msg)

                # ---- PUBLICAÇÃO TF ----
                t = TransformStamped()
                t.header.stamp = self.get_clock().now().to_msg()
                t.header.frame_id = "base_link"
                t.child_frame_id = "imu_link"

                t.transform.translation.x = 0.0
                t.transform.translation.y = 0.0
                t.transform.translation.z = 0.0

                t.transform.rotation.w = w
                t.transform.rotation.x = x
                t.transform.rotation.y = y
                t.transform.rotation.z = z

                self.tf_broadcaster.sendTransform(t)

        except Exception as e:
            self.get_logger().warn(f"Error in read_serial: {e}")


def main(args=None):
    rclpy.init(args=args)
    node = IMUNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
