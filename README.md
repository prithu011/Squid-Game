# 🟥🟩 Red Light, Green Light – Multiplayer (Python + OpenGL)

A simple **multiplayer version** of the classic “Red Light, Green Light” game, built with **Python, PyOpenGL, and Pygame**.  
Two players share one keyboard and race to the finish line – but beware: if you move during **Red Light**, you’re eliminated!

---

## 🎮 Game Concept

- **Players:**

  - **Player 1:** `W` (forward), `A/D` (optional left/right)
  - **Player 2:** `↑` (forward), `←/→` (optional left/right)

- **Music-Controlled Gameplay:**

  - **Green Light:** music playing → players can move
  - **Red Light:** music stopped → players must freeze

- **Game End Conditions:**
  - Reach finish line → **Win**
  - Move during Red Light → **Eliminated**

---

## 🕹️ Gameplay Mechanics

### Player Movement

- Forward-only movement (with optional sideways).
- Smooth frame-based updates using delta-time.

### Music-Driven Light

```python
if pygame.mixer.music.get_busy():
    current_light = "GREEN"
else:
    current_light = "RED"

```

| Member                         | Responsibilities                                           |
| ------------------------------ | ---------------------------------------------------------- |
| **Toha Nahin**                 | Player 1 controls & collision detection                    |
| **Tanjum Ibnul Mahmud Prithu** | Player 2 controls & collision detection                    |
| **Suprio Biswas Mugdha**       | Environment rendering, camera control, music/light control |
