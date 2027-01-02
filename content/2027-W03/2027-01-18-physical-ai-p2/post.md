---
date: 2027-01-18
series: physical-ai
part: 2
title: "A turn factor tuned on one drive"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://github.com/nghiep-pham-ecosys/physic-ai-for-everyone/pull/25
  - https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html
image_alt: "A table card about wheel odometry in simulation, position error at the end of a drive: factor 0.93 on paper, computed on the recorded drive that chose it, 0.01 m; 0.93 driven on other drives, 0.12 to 0.15 m; 0.92 driven on three new routes, 0.02 to 0.07 m; no factor on those routes, 0.58 to 0.94 m. Lesson: test a factor on a drive that did not choose it."
status: approved
work: pai-odometry-error
card:
  layout: table
  theme: light
  headline: "0.01 m on paper, 0.15 m when driven"
  rows:
    - ["0.93 on paper, same drive", "0.01 m"]
    - ["0.93 driven, other drives", "0.12 to 0.15 m"]
    - ["0.92 driven, new routes", "0.02 to 0.07 m"]
    - ["No factor, new routes", "0.58 to 0.94 m"]
  lesson: "Test a factor on a drive that did not choose it."
---

## linkedin

0.01 m: that was my robot's position error on paper, with a turn factor fitted to one recorded drive. When it really drove with that factor, on other drives, it ended 0.12 to 0.15 m off.

It is a Gazebo simulation, lesson 06 of physic-ai-for-everyone, my ROS 2 course (pull request 25). The robot works out its pose from its two wheels:

forward = (left + right) / 2
turn = (right - left) / wheel separation

The robot turned further than its wheels reported. So the controller has a correction factor for the wheel separation.

I chose 0.93 from the wheel angles of one recorded drive, and computed the 0.01 m from the same recording. The controller had not run with it yet.

Over ten drives around two obstacles, the best factor lay from 0.909 to 0.930.

In steady turns the wheels reported 0.89 to 0.90 of the true angle. While the turn rate changed at low speed, up to all of it. Every drive mixes the two.

I took 0.92 as a compromise and drove three routes that had no part in the choice. They ended 0.02 to 0.07 m off, against 0.58 to 0.94 m without a factor.

The limits: simulation only, one or two runs per route, and no head-to-head test of the two factors. Why it turns further is not confirmed.

The lesson: a calibration is only worth something when you drive it, on a route that did not choose it.

How do you pick the drives that test a calibration, and what surprised you?

Part 2 of my Physical AI notes.

#ROS2 #Robotics #PhysicalAI #Simulation

## x

0.01 m off on paper: my robot's turn factor, checked on the recorded drive that chose it. Really driven on other drives (simulation): 0.12 to 0.15 m off.

The best factor changed with the drive, from 0.909 to 0.930. So test a calibration on a drive that did not choose it.

## facebook

My simulated robot works out where it is from how far its two wheels have rolled. But it turns a little further than its wheels say.

I chose one number to correct that, from the recording of one drive. Recalculated with it, that drive was only 0.01 m off. But when the robot really drove with the number, on other drives, it ended 0.12 to 0.15 m off.

The best number changed from drive to drive. So I chose a compromise and tested it on three new routes: 0.02 to 0.07 m off.

The lesson: test a correction on a drive that did not help to choose it.

Part 2 of my Physical AI notes.

## telegram

0.01 m: my simulated robot's position error on paper, with a turn factor fitted to one recorded drive. Really driven with that factor, on other drives, it ended 0.12 to 0.15 m off.

Lesson 06 of physic-ai-for-everyone (pull request 25) computes the pose from the wheels. The robot turns further than its wheels report, so the controller gets a factor for the wheel separation. My first one, 0.93, was chosen and checked on the same recording.

Over ten drives the best factor lay between 0.909 and 0.930. I took 0.92 and drove three routes that had no part in the choice: 0.02 to 0.07 m off, against 0.58 to 0.94 m without a factor.

Simulation only, one or two runs per route. The two factors drove different routes, so this is no head-to-head test.

Lesson: a calibration is only worth something when you drive it, on a route that did not choose it.

Part 2 of my Physical AI notes.
