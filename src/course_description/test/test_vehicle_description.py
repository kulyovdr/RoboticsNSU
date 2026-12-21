from pathlib import Path
import xml.etree.ElementTree as ET

import pytest
import xacro


@pytest.fixture(scope='module')
def robot():
    xacro_path = Path(__file__).resolve().parents[1] / 'urdf' / 'vehicle.urdf.xacro'
    return ET.fromstring(xacro.process_file(str(xacro_path)).toxml())


def test_required_frames_are_present(robot):
    link_names = {link.attrib['name'] for link in robot.findall('link')}
    assert {'base_link', 'camera_link', 'lidar_link', 'imu_link'} <= link_names


def test_sensor_frames_are_fixed_direct_children_of_base(robot):
    joints = {joint.attrib['name']: joint for joint in robot.findall('joint')}
    for joint_name, child in (
            ('camera_joint', 'camera_link'),
            ('lidar_joint', 'lidar_link'),
            ('imu_joint', 'imu_link')):
        joint = joints[joint_name]
        assert joint.attrib['type'] == 'fixed'
        assert joint.find('parent').attrib['link'] == 'base_link'
        assert joint.find('child').attrib['link'] == child
        assert joint.find('origin').attrib['xyz'] == '0.28 0 0.38'


def test_wheel_geometry_and_parameterized_positions(robot):
    joints = {joint.attrib['name']: joint for joint in robot.findall('joint')}
    expected = {
        'front_left_wheel_joint': ('0.4', '0.31'),
        'front_right_wheel_joint': ('0.4', '-0.31'),
        'rear_left_wheel_joint': ('-0.4', '0.31'),
        'rear_right_wheel_joint': ('-0.4', '-0.31'),
    }
    for name, (x, y) in expected.items():
        joint = joints[name]
        assert joint.attrib['type'] == 'continuous'
        origin = joint.find('origin').attrib['xyz'].split()
        assert origin == [x, y, '0.12']
        assert joint.find('axis').attrib['xyz'] == '0 1 0'

    for link in robot.findall('link'):
        if not link.attrib['name'].endswith('_wheel'):
            continue
        cylinder = link.find('visual/geometry/cylinder')
        assert cylinder.attrib == {'radius': '0.12', 'length': '0.07'}
        assert link.find('collision/geometry/cylinder').attrib == cylinder.attrib


def test_body_visual_and_collision_have_matching_si_dimensions(robot):
    base = next(link for link in robot.findall('link')
                if link.attrib['name'] == 'base_link')
    visual_box = base.find('visual/geometry/box')
    collision_box = base.find('collision/geometry/box')
    assert visual_box.attrib == {'size': '1.05 0.52 0.22'}
    assert collision_box.attrib == visual_box.attrib
    assert base.find('visual/origin').attrib['xyz'] == '0 0 0.12'
    assert base.find('collision/origin').attrib['xyz'] == '0 0 0.12'


def test_sensor_joints_do_not_create_multiple_parents_or_cycles(robot):
    parents = {}
    children = set()
    for joint in robot.findall('joint'):
        parent = joint.find('parent').attrib['link']
        child = joint.find('child').attrib['link']
        assert child not in parents
        parents[child] = parent
        children.add(child)

    links = {link.attrib['name'] for link in robot.findall('link')}
    roots = links - children
    assert roots == {'base_link'}
    for link in links:
        visited = set()
        current = link
        while current in parents:
            assert current not in visited
            visited.add(current)
            current = parents[current]
