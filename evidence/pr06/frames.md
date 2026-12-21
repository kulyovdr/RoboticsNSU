# Дерево систем координат ПР06

Соглашение об осях REP-103: X направлена вперёд, Y — влево, Z — вверх.
Фиксированные преобразования публикует `robot_state_publisher`; у каждого
соединения ровно один родитель и один дочерний элемент.

| Родитель | Дочерний элемент | Соединение | XYZ (м) | RPY (рад) | Издатель |
| --- | --- | --- | --- | --- | --- |
| `base_link` | `camera_link` | `camera_joint` (неподвижное) | `0.28 0 0.38` | `0 0 0` | `robot_state_publisher`, топик `/tf_static` |
| `camera_link` | `camera_optical_frame` | `camera_optical_joint` (неподвижное) | `0 0 0` | `-1.57079632679 0 -1.57079632679` | `robot_state_publisher`, топик `/tf_static` |
| `base_link` | `lidar_link` | `lidar_joint` (неподвижное) | `0.28 0 0.38` | `0 0 0` | `robot_state_publisher`, топик `/tf_static` |
| `base_link` | `imu_link` | `imu_joint` (неподвижное) | `0.28 0 0.38` | `0 0 0` | `robot_state_publisher`, топик `/tf_static` |
| `base_link` | `front_left_wheel` | `front_left_wheel_joint` (непрерывное вращение) | `0.4 0.31 0.12` | `0 0 0` | `robot_state_publisher`, топик `/tf`, данные из `/joint_states` |
| `base_link` | `front_right_wheel` | `front_right_wheel_joint` (непрерывное вращение) | `0.4 -0.31 0.12` | `0 0 0` | `robot_state_publisher`, топик `/tf`, данные из `/joint_states` |
| `base_link` | `rear_left_wheel` | `rear_left_wheel_joint` (непрерывное вращение) | `-0.4 0.31 0.12` | `0 0 0` | `robot_state_publisher`, топик `/tf`, данные из `/joint_states` |
| `base_link` | `rear_right_wheel` | `rear_right_wheel_joint` (непрерывное вращение) | `-0.4 -0.31 0.12` | `0 0 0` | `robot_state_publisher`, топик `/tf`, данные из `/joint_states` |

Команда `view_frames` показала `base_link` корнем с фиксированными системами
координат камеры, её оптической системы, лидара и IMU. Системы координат колёс
отсутствуют, пока сообщение `JointState` не содержит имён соответствующих
соединений. Второго издателя этих преобразований нет.

## Ошибка родителя лидара

Ожидаемая связь: `base_link` → `lidar_link` со смещением `(0.28, 0, 0.38)`.

Для воспроизведения временно задайте родителем `lidar_joint` элемент
`camera_link`, не меняя смещение. Развёрнутый XML всё ещё проходит `check_urdf`,
но `tf2_echo base_link lidar_link` показывает `(0.56, 0, 0.76)`: смещение камеры
складывается со смещением лидара. Тест
`test_sensor_frames_are_fixed_direct_children_of_base` завершается ошибкой:
фактический родитель `camera_link`, ожидаемый — `base_link`. Возврат `base_link`
восстанавливает успешный тест и преобразование `(0.28, 0, 0.38)`.

Ошибка была воспроизведена временным изменением без коммита, после чего связь
восстановлена. Отдельная ветка или коммит с дефектом, требуемые инструкцией
курса, не создавались, поскольку работа остановлена до первого коммита ПР06.
