"""Toy example: a turn correction computed from one drive is exact for that drive and wrong on the next one.

Two drives go around the same rectangle, 3.0 m by 2.5 m, with four left turns of 90 degrees. The wheels measure straight
lines exactly but report only a part of each turn. That part depends on how the robot turns: 0.90 in a steady turn, all
of it while the turn rate changes. The two drives mix these differently. The shares are made up to sit near what lesson
06 of physic-ai-for-everyone measured in Gazebo (pull request 25): 0.89 to 0.90 in steady turns, up to all of it while
the turn rate changes, and a best factor per drive between 0.909 and 0.930.
The pose arithmetic is that of the lesson's odometry.py; every turn here happens on the spot.

Run: python factor.py   (output: factor.expected)
"""

import math

SIDES = [3.0, 2.5, 3.0, 2.5]  # metres; a 90 degree left turn follows each side
STEADY, CHANGING = 0.90, 1.00  # the part of a true turn that the wheels report


def reported(steady_share):
    """The part of every turn the wheels report on this drive."""
    return steady_share * STEADY + (1 - steady_share) * CHANGING


def error(part, factor):
    """(metres, degrees) between the believed pose and the true one after the whole drive.

    The factor multiplies the wheel separation, so the believed turn is the reported turn divided by it.
    """
    x = y = heading = 0.0
    for side in SIDES:
        x += side * math.cos(heading)
        y += side * math.sin(heading)
        heading += math.pi / 2 * part / factor
    return math.hypot(x, y), abs(math.degrees(heading - 2 * math.pi))  # the true drive ends where it began


drives = {"A": reported(0.70), "B": reported(0.90)}
tuned_on_a = drives["A"]

for name, part in drives.items():
    print(f"drive {name}: best factor {part:.2f}")
for label, factor in (("no factor", 1.0), ("tuned on A", tuned_on_a)):
    for name, part in drives.items():
        metres, degrees = error(part, factor)
        print(f"{label:<10} {factor:.2f}  drive {name}: {metres:.2f} m, {degrees:.1f} degrees off")
