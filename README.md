# Mud & Sherrin

A small, original Australian-rules-football-inspired desktop game built with Python and Pygame. It uses fictional teams and simple drawn graphics—no official league branding, team logos, or player likenesses.

## Run it

Requires Python 3.9+.

```bash
python -m pip install -r requirements.txt
python mud_sherrin.py
```

## Play

- **WASD / arrow keys:** move your selected player
- **Mouse:** aim kicks and handballs
- **Hold Space, release Space:** charge and kick
- **E:** quick handball to a teammate toward the cursor
- **Q:** attempt a tackle when close to an opponent with the ball
- **Tab:** switch to the teammate nearest the ball
- **F:** cycle team formations
- **Esc:** pause / resume

Score by kicking through the large central goal opening at either end (6 points), or through the outer posts (1 point). Four short arcade quarters are played; the side that attacks right in the first and third quarters attacks left in the second and fourth. The wind shifts with the weather and affects kicks. Your players have stamina, and the opposing side moves, contests possession, tackles, and shoots.

This is an arcade prototype, not a simulation of every rule or a licensed AFL product.
