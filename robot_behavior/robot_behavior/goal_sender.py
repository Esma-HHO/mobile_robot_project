#!/usr/bin/env python3
import math

import rclpy
from rclpy.duration import Duration
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

# (isim, x, y, yaw) -> map cercevesinde. map(0,0) = robotun spawn noktasi.
GOALS = [
    ('G1 - Kuzeybati oda', 0.3, 3.0, math.pi / 2),
    ('G2 - Kuzeydogu oda', 7.2, 1.6, math.pi / 2),  # engellere 1.14 m: yerinde donus guvenli
    ('G3 - Koridor dogu ucu', 9.0, 0.0, math.pi),
    ('G4 - Baslangic noktasi', 0.0, 0.0, 0.0),
]
GOAL_TIMEOUT = 120.0  # saniye; bir hedef bundan uzun surerse iptal edilir


def make_pose(nav, x, y, yaw):
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = nav.get_clock().now().to_msg()
    pose.pose.position.x = x
    pose.pose.position.y = y
    # yaw -> quaternion (sadece z ekseni etrafinda donus)
    pose.pose.orientation.z = math.sin(yaw / 2.0)
    pose.pose.orientation.w = math.cos(yaw / 2.0)
    return pose


def main():
    rclpy.init()
    nav = BasicNavigator(node_name='goal_sender')
    log = nav.get_logger()

    # waitUntilNav2Active() kullanilmiyor: AMCL'e (0,0) baslangic pozunu
    # tekrar yayinliyor. goToPose() action server'i zaten kendisi bekliyor.
    results = []
    for name, x, y, yaw in GOALS:
        log.info(f'{name}: x={x:.2f} y={y:.2f} yaw={math.degrees(yaw):.0f} derece')
        if nav.goToPose(make_pose(nav, x, y, yaw)) is None:
            results.append((name, 'REDDEDILDI'))
            continue

        i = 0
        while not nav.isTaskComplete():  # her cagri ~0.1 s bekler
            i += 1
            fb = nav.getFeedback()
            if fb is None or i % 20 != 0:  # ~2 saniyede bir log
                continue
            elapsed = Duration.from_msg(fb.navigation_time).nanoseconds / 1e9
            log.info(f'  kalan mesafe: {fb.distance_remaining:.2f} m, '
                     f'sure: {elapsed:.0f} s, recovery: {fb.number_of_recoveries}')
            if elapsed > GOAL_TIMEOUT:
                log.warn('  zaman asimi, hedef iptal ediliyor')
                nav.cancelTask()

        result = nav.getResult()
        if result == TaskResult.SUCCEEDED:
            results.append((name, 'BASARILI'))
        elif result == TaskResult.CANCELED:
            results.append((name, 'IPTAL'))
        else:
            code, msg = nav.getTaskError()
            results.append((name, f'BASARISIZ (kod {code}: {msg})'))
        log.info(f'{name} -> {results[-1][1]}')

    log.info('===== OZET =====')
    for name, status in results:
        log.info(f'{name}: {status}')

    nav.destroyNode()
    rclpy.shutdown()


if __name__ == '__main__':
    main()