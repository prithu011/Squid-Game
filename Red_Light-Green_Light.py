from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import time
import random

# Camera orbit controls
camRadius = 1100.0
camTheta = 450.0
camHeight = 900.0

# Grid params
GRID_LENGTH = 1200 
TILE = 60

fovY = 120

# Add these global variables with the existing ones
last_rotation_time = time.time()
rotation_interval = random.uniform(3, 7)
target_rotation = 180  
current_rotation = 180  
doll_head_rotation = 180 
rotation_speed = 2  

# Doll variables
doll_x = 0
doll_y = -GRID_LENGTH + 200  
doll_head_rotation = 0
doll_rotate_time = 0
doll_state = "backward" 

# Player positions and movement
player1_x = -300.0
player1_y = 1150.0 
player2_x = 300.0
player2_y = 1150.0 

# Track previous positions for movement detection
player1_prev_x = player1_x
player1_prev_y = player1_y
player2_prev_x = player2_x
player2_prev_y = player2_y

MOVE_SPEED = 8.0
WALL_GAP = 50.0 
PLAYER_GAP = 600.0  

# Player speeds (can be boosted by collecting coins)
player1_speed = MOVE_SPEED
player2_speed = MOVE_SPEED

# Player coin counters
player1_coins = 0
player2_coins = 0

# NEW: Safe zone tracking
player1_in_safe_zone = False
player2_in_safe_zone = False

# Timer variables
game_time = 45.0  

start_time = None
game_over = False
winner = ""

# Death effect globals 
player1_dead = False
player2_dead = False
blood_particles = []  

# Bullet system
bullets = [] 
BULLET_SPEED = 100.0
BULLET_SIZE = 20.0 

# Gold coins
NUM_COINS = 12
coins = []
COIN_RADIUS = 25
COLLISION_DISTANCE = 50

# Required coins to win
REQUIRED_COINS = 5

# Finish line position (black line in front of doll)
FINISH_LINE_Y = -GRID_LENGTH + 400  

# NEW: Define safe zone boundaries
SAFE_ZONE_START_Y = FINISH_LINE_Y  # Start of safe zone
SAFE_ZONE_END_Y = -GRID_LENGTH + 100  # End of safe zone (near the wall)

# Initialize coins at random positions
def init_coins():
    global coins
    coins = []
    for _ in range(NUM_COINS):
        # Generate random position within the field boundaries
        x = random.uniform(-GRID_LENGTH + 200, GRID_LENGTH - 200)
        y = random.uniform(-GRID_LENGTH + 600, GRID_LENGTH - 200) 
        coins.append({'x': x, 'y': y, 'collected': False})

def create_blood_particles(x, y, count=30):
    # Create blood particles at the given position
    global blood_particles
    for _ in range(count):
        particle = {
            'x': x + random.uniform(-40, 40),
            'y': y + random.uniform(-40, 40),
            'z': random.uniform(5, 25),
            'dx': random.uniform(-3, 3),
            'dy': random.uniform(-3, 3),
            'dz': random.uniform(2, 5),
            'life': 1.0
        }
        blood_particles.append(particle)

def update_blood_particles():
    # Update blood particle positions and life
    global blood_particles
    for particle in blood_particles[:]: 
        particle['x'] += particle['dx']
        particle['y'] += particle['dy']
        particle['z'] += particle['dz']
        particle['dz'] -= 0.15 
        particle['life'] -= 0.015
        
        # Remove particles that hit the ground or are too old
        if particle['z'] <= 0 or particle['life'] <= 0:
            blood_particles.remove(particle)

def draw_blood_particles():
    # Draw blood particles as red points
    glPointSize(10)
    glBegin(GL_POINTS)
    for particle in blood_particles:
        alpha = particle['life']
        glColor4f(0.9, 0.0, 0.0, alpha) 
        glVertex3f(particle['x'], particle['y'], particle['z'])
    glEnd()

def create_bullet(target_x, target_y, target_player):
    # Create a bullet from a random position aimed at the moving player
    global bullets
    
    # Random spawn position around the perimeter
    spawn_positions = [
        (-GRID_LENGTH + 100, random.uniform(-GRID_LENGTH + 200, GRID_LENGTH - 200)),  
        (GRID_LENGTH - 100, random.uniform(-GRID_LENGTH + 200, GRID_LENGTH - 200)),   
        (random.uniform(-GRID_LENGTH + 200, GRID_LENGTH - 200), GRID_LENGTH - 100),   
        (random.uniform(-GRID_LENGTH + 200, GRID_LENGTH - 200), -GRID_LENGTH + 100)  
    ]
    
    spawn_x, spawn_y = random.choice(spawn_positions)
    spawn_z = random.uniform(100, 200) 
    
    # Calculate direction to target
    dx = target_x - spawn_x
    dy = target_y - spawn_y
    dz = 50 - spawn_z  
    
    # Normalize direction and apply speed
    distance = math.sqrt(dx*dx + dy*dy + dz*dz)
    if distance > 0:
        dx = (dx / distance) * BULLET_SPEED
        dy = (dy / distance) * BULLET_SPEED
        dz = (dz / distance) * BULLET_SPEED
    
    bullet = {
        'x': spawn_x,
        'y': spawn_y,
        'z': spawn_z,
        'dx': dx,
        'dy': dy,
        'dz': dz,
        'target_x': target_x,
        'target_y': target_y,
        'target_player': target_player,
        'life': 3.0  
    }
    
    bullets.append(bullet)
    print(f"Bullet fired at Player {target_player}!")

def update_bullets():
    # Update bullet positions and check for hits
    global bullets, player1_dead, player2_dead
    
    for bullet in bullets[:]:
        # Update position
        bullet['x'] += bullet['dx']
        bullet['y'] += bullet['dy']
        bullet['z'] += bullet['dz']
        bullet['life'] -= 0.016  # ~60 FPS
        
        # Check for collision with players
        if not player1_dead and bullet['target_player'] == 1:
            dist = math.sqrt((bullet['x'] - player1_x)**2 + (bullet['y'] - player1_y)**2 + (bullet['z'] - 50)**2)
            if dist < 30:  
                player1_dead = True
                create_blood_particles(player1_x, player1_y)
                bullets.remove(bullet)
                print("Player 1 shot and killed!")
                continue
                
        if not player2_dead and bullet['target_player'] == 2:
            dist = math.sqrt((bullet['x'] - player2_x)**2 + (bullet['y'] - player2_y)**2 + (bullet['z'] - 50)**2)
            if dist < 30:  
                player2_dead = True
                create_blood_particles(player2_x, player2_y)
                bullets.remove(bullet)
                print("Player 2 shot and killed!")
                continue
        
        # Remove bullets that hit ground or expire
        if bullet['z'] <= 0 or bullet['life'] <= 0:
            bullets.remove(bullet)

def draw_bullets():
    # Draw bullets as large, bright yellow spheres with glow effect
    for bullet in bullets:
        glPushMatrix()
        glTranslatef(bullet['x'], bullet['y'], bullet['z'])
        # Draw glow (large, semi-transparent sphere)
        glColor4f(1.0, 1.0, 0.3, 1) 
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        quad = gluNewQuadric()
        gluSphere(quad, BULLET_SIZE * 1.8, 12, 12)
        glDisable(GL_BLEND)
        # Draw main bullet (solid, intense yellow)
        glColor3f(1.0, 1.0, 0.0)
        gluSphere(quad, BULLET_SIZE, 16, 16)
        glPopMatrix()

def is_in_safe_zone(y):
    """Check if a y-coordinate is in the safe zone"""
    return y <= SAFE_ZONE_START_Y

def update_safe_zone_status():
    """Update safe zone status for both players"""
    global player1_in_safe_zone, player2_in_safe_zone
    
    # Player 1 safe zone logic
    if not player1_dead:
        currently_in_safe = is_in_safe_zone(player1_y)
        
        # If player just entered safe zone and has enough coins
        if currently_in_safe and not player1_in_safe_zone and player1_coins >= REQUIRED_COINS:
            player1_in_safe_zone = True
            print("Player 1 entered SAFE ZONE! Red light rules no longer apply.")
        
        # If player left safe zone (re-entered playing field)
        elif not currently_in_safe and player1_in_safe_zone:
            player1_in_safe_zone = False
            print("Player 1 left SAFE ZONE! Red light rules now apply again.")
    
    # Player 2 safe zone logic
    if not player2_dead:
        currently_in_safe = is_in_safe_zone(player2_y)
        
        # If player just entered safe zone and has enough coins
        if currently_in_safe and not player2_in_safe_zone and player2_coins >= REQUIRED_COINS:
            player2_in_safe_zone = True
            print("Player 2 entered SAFE ZONE! Red light rules no longer apply.")
        
        # If player left safe zone (re-entered playing field)
        elif not currently_in_safe and player2_in_safe_zone:
            player2_in_safe_zone = False
            print("Player 2 left SAFE ZONE! Red light rules now apply again.")

def check_movement_during_red_light():
    """Shoot players if they move during red light, unless they're in safe zone"""
    global player1_prev_x, player1_prev_y, player2_prev_x, player2_prev_y

    # Only check during red light (when doll is facing players)
    if current_rotation != 0: 
        player1_prev_x = player1_x
        player1_prev_y = player1_y
        player2_prev_x = player2_x
        player2_prev_y = player2_y
        return

    # RED LIGHT - Check movement
    if not player1_dead:
        player_moved = (player1_x != player1_prev_x or player1_y != player1_prev_y)
        # Only shoot if player moved AND they're not in safe zone
        if player_moved and not player1_in_safe_zone:
            create_bullet(player1_x, player1_y, 1)
            print("Player 1 moved during RED LIGHT and got shot!")

    if not player2_dead:
        player_moved = (player2_x != player2_prev_x or player2_y != player2_prev_y)
        # Only shoot if player moved AND they're not in safe zone
        if player_moved and not player2_in_safe_zone:
            create_bullet(player2_x, player2_y, 2)
            print("Player 2 moved during RED LIGHT and got shot!")

    # Update previous positions after checking
    player1_prev_x = player1_x
    player1_prev_y = player1_y
    player2_prev_x = player2_x
    player2_prev_y = player2_y

# Initialize/Reset game
def reset_game():
    global player1_coins, player2_coins, game_time, start_time, game_over, winner
    global player1_speed, player2_speed, player1_x, player1_y, player2_x, player2_y
    global player1_dead, player2_dead, blood_particles, bullets
    global player1_prev_x, player1_prev_y, player2_prev_x, player2_prev_y
    global player1_in_safe_zone, player2_in_safe_zone  # NEW: Reset safe zone status
    
    player1_coins = 0
    player2_coins = 0
    game_time = 45.0
    start_time = time.time()
    game_over = False
    winner = ""
    player1_speed = MOVE_SPEED
    player2_speed = MOVE_SPEED
    
    # Reset death effects
    player1_dead = False
    player2_dead = False
    blood_particles = []
    bullets = []
    
    # Reset safe zone status
    player1_in_safe_zone = False
    player2_in_safe_zone = False
    
    # Reset player positions
    player1_x = -300.0
    player1_y = 1150.0
    player2_x = 300.0
    player2_y = 1150.0
    
    # Reset previous positions and light state
    player1_prev_x = player1_x
    player1_prev_y = player1_y
    player2_prev_x = player2_x
    player2_prev_y = player2_y
    
    global previous_light_state
    previous_light_state = "green"
    
    init_coins()

# Key state tracking
keys_pressed = {
    'w': False, 's': False, 'a': False, 'd': False,  
    'i': False, 'k': False, 'j': False, 'l': False, 
    'up': False, 'down': False, 'left': False, 'right': False  
}

# Text drawing function
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    
    # Set up an orthographic projection that matches window coordinates
    width = glutGet(GLUT_WINDOW_WIDTH)
    height = glutGet(GLUT_WINDOW_HEIGHT)
    gluOrtho2D(0, width, 0, height)
    
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    # Draw text at (x, y) in screen coordinates
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    
    # Restore original projection and modelview matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

# Drawing Functions 
def drawGridAndBounds():
    # Black and White checkerboard floor
    glPushMatrix()
    for x in range(-GRID_LENGTH, GRID_LENGTH, TILE):
        for y in range(-GRID_LENGTH, GRID_LENGTH, TILE):
            idx = ((x // TILE) + (y // TILE)) & 1
            if idx == 0:
                glColor3f(0.76, 0.70, 0.50) 
            else:
                glColor3f(0.0, 0.0, 0.0)
            glBegin(GL_QUADS)
            glVertex3f(x, y + TILE, 0)
            glVertex3f(x + TILE, y + TILE, 0)
            glVertex3f(x + TILE, y, 0)
            glVertex3f(x, y, 0)
            glEnd()

    wallH = 250

    # Red borders
    glColor3f(1.0, 0.0, 0.0)

    # +X wall
    glBegin(GL_QUADS)
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, wallH)
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, wallH)
    glEnd()

    # -X wall
    glBegin(GL_QUADS)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, wallH)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, wallH)
    glEnd()

    # +Y wall (starting area)
    glBegin(GL_QUADS)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, 0)
    glVertex3f(GRID_LENGTH, GRID_LENGTH, wallH)
    glVertex3f(-GRID_LENGTH, GRID_LENGTH, wallH)
    glEnd()

    # -Y wall (near doll)
    glBegin(GL_QUADS)
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, 0)
    glVertex3f(-GRID_LENGTH, -GRID_LENGTH, wallH)
    glVertex3f(GRID_LENGTH, -GRID_LENGTH, wallH)
    glEnd()

    # White FINISH LINE (in front of doll)
    glColor3f(1.0, 1.0, 1.0)  
    line_width = 20
    glBegin(GL_QUADS)
    glVertex3f(-GRID_LENGTH, FINISH_LINE_Y - line_width/2, 1)  
    glVertex3f(GRID_LENGTH, FINISH_LINE_Y - line_width/2, 1)
    glVertex3f(GRID_LENGTH, FINISH_LINE_Y + line_width/2, 1)
    glVertex3f(-GRID_LENGTH, FINISH_LINE_Y + line_width/2, 1)
    glEnd()

    # NEW: Draw SAFE ZONE indicator (green tinted area behind finish line)
    glColor4f(0.0, 1.0, 0.0, 0.2)  # Semi-transparent green
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glBegin(GL_QUADS)
    glVertex3f(-GRID_LENGTH, SAFE_ZONE_END_Y, 2)  
    glVertex3f(GRID_LENGTH, SAFE_ZONE_END_Y, 2)
    glVertex3f(GRID_LENGTH, SAFE_ZONE_START_Y, 2)
    glVertex3f(-GRID_LENGTH, SAFE_ZONE_START_Y, 2)
    glEnd()
    glDisable(GL_BLEND)

    glPopMatrix()

def draw_gold_coin(x, y, z=50): 
    # Draw a gold coin as a flat cylinder floating above ground
    glPushMatrix()
    glTranslatef(x, y, z)
    glColor3f(1.0, 0.84, 0.0) 
    
    # Draw the coin as a flat cylinder
    glRotatef(90, 1, 0, 0) 
    quad = gluNewQuadric()
    gluCylinder(quad, COIN_RADIUS, COIN_RADIUS, 8, 16, 1)
    
    # Add top and bottom circles for the coin
    glColor3f(1.0, 0.9, 0.1)  
    gluDisk(quad, 0, COIN_RADIUS, 16, 1)
    glTranslatef(0, 0, 8)
    gluDisk(quad, 0, COIN_RADIUS, 16, 1)
    
    glPopMatrix()

def draw_coins():
    # Draw all uncollected coins
    for coin in coins:
        if not coin['collected']:
            draw_gold_coin(coin['x'], coin['y'])

def check_coin_collision(player_x, player_y, player_num):
    # Check if a player collides with any coins
    global player1_speed, player2_speed, player1_coins, player2_coins
    
    for coin in coins:
        if not coin['collected']:
            # Calculate distance between player and coin
            distance = math.sqrt((player_x - coin['x'])**2 + (player_y - coin['y'])**2)
            
            if distance < COLLISION_DISTANCE:
                coin['collected'] = True
                
                # Increase player speed and coin count
                if player_num == 1:
                    player1_speed += 0.5
                    player1_coins += 1
                    print(f"Player 1 collected a coin! Total coins: {player1_coins}, Speed: {player1_speed}")
                else:
                    player2_speed += 0.5
                    player2_coins += 1
                    print(f"Player 2 collected a coin! Total coins: {player2_coins}, Speed: {player2_speed}")

winner_list = []

def check_finish_line():
    # Check if any player has reached the finish line with enough coins
    global player1_dead, player2_dead, winner_list, game_over
    
    # Player 1, reached finish line
    if not player1_dead and player1_y <= FINISH_LINE_Y:
        if player1_coins >= REQUIRED_COINS:
            if "Player 1 (Green)" not in winner_list:
                winner_list.append("Player 1 (Green)")
                print("Player 1 finished with enough coins!")
        else:
            create_bullet(player1_x, player1_y, 1)
            print(f"Player 1 reached finish line without {REQUIRED_COINS} coins - ELIMINATED!")
    
    # Player 2, reached finish line
    if not player2_dead and player2_y <= FINISH_LINE_Y:
        if player2_coins >= REQUIRED_COINS:
            if "Player 2 (Purple)" not in winner_list:
                winner_list.append("Player 2 (Purple)")
                print("Player 2 finished with enough coins!")
        else:
            create_bullet(player2_x, player2_y, 2)
            print(f"Player 2 reached finish line without {REQUIRED_COINS} coins - ELIMINATED!")

    # End game if both players are dead
    if player1_dead and player2_dead:
        game_over = True
        print("Both players are dead. Game Over!")

def update_timer():
    # Update the game timer and eliminate players who didn't finish
    global game_time, start_time, player1_dead, player2_dead, game_over, winner_list
    
    if game_over or start_time is None:
        return
    
    current_time = time.time()
    elapsed_time = current_time - start_time
    game_time = max(0, 45.0 - elapsed_time)
    
    if game_time <= 0:
        # Time is up => eliminate players who haven't reached finish line
        if not player1_dead and player1_y > FINISH_LINE_Y:
            create_bullet(player1_x, player1_y, 1)
            print("Player 1 didn't reach finish line in time - ELIMINATED!")
        if not player2_dead and player2_y > FINISH_LINE_Y:
            create_bullet(player2_x, player2_y, 2)
            print("Player 2 didn't reach finish line in time - ELIMINATED!")
        
        # End game if both players dead or everyone finished
        if (player1_dead or player1_y <= FINISH_LINE_Y) and (player2_dead or player2_y <= FINISH_LINE_Y):
            game_over = True
            if winner_list:
                print("Game Over! Winners:", ", ".join(winner_list))
            else:
                print("Game Over! No one won.")

def get_safe_zone_status_text(player_num):
    """Get safe zone status text for a player"""
    if player_num == 1:
        if player1_in_safe_zone:
            return "SAFE ZONE - Red light immunity"
        elif is_in_safe_zone(player1_y) and player1_coins >= REQUIRED_COINS:
            return "In safe zone area"
        else:
            return "Must follow red light rules"
    else:
        if player2_in_safe_zone:
            return "SAFE ZONE - Red light immunity"
        elif is_in_safe_zone(player2_y) and player2_coins >= REQUIRED_COINS:
            return "In safe zone area" 
        else:
            return "Must follow red light rules"

def draw_ui():  
    # Timer
    draw_text(10, 770, f"Time: {int(game_time)}s")

    # Red Light / Green Light status
    light_status = "RED LIGHT - STOP!" if current_rotation == 0 else "GREEN LIGHT - GO!"
    draw_text(10, 740, f"Status: {light_status}")
    
    # Player coin counters
    draw_text(10, 710, f"Player 1 (Green) Coins: {player1_coins}/{REQUIRED_COINS}")
    draw_text(10, 680, f"Player 2 (Purple) Coins: {player2_coins}/{REQUIRED_COINS}")
    
    # NEW: Safe zone status
    draw_text(10, 650, f"P1 Status: {get_safe_zone_status_text(1)}")
    draw_text(10, 620, f"P2 Status: {get_safe_zone_status_text(2)}")
    
    # Game status
    if game_over:
        draw_text(10, 590, f"Winners: {', '.join(winner_list) if winner_list else 'None'}")
        draw_text(10, 560, "Press 'R' to restart")
    else:
        remaining_coins = sum(1 for coin in coins if not coin['collected'])
        draw_text(10, 590, f"Coins remaining: {remaining_coins}")
        draw_text(10, 560, f"Collect {REQUIRED_COINS} coins and reach finish line!")

def draw_box(w, d, h):
    # Draw a rectangular box using a unit cube scaled to (w, d, h)
    glPushMatrix()
    glScalef(w, d, h)
    glutSolidCube(1.0)
    glPopMatrix()

def draw_doll(x, z, y, head_rotation=0):
    # Draw the doll with head rotation
    glPushMatrix()
    glTranslatef(x, y, z)
    glScalef(2.5, 2.5, 2.5)  
    
    # Body 
    glColor3f(1.0, 0.5, 0.0)  
    h = 160  
    base_w = 100 
    top_w = 60   
    
    # Draw yellow top part 
    glColor3f(1.0, 1.0, 0.0)  
    glBegin(GL_QUADS)
    # Front top
    glVertex3f(-top_w/2, 0, h-40)  
    glVertex3f(top_w/2, 0, h-40)
    glVertex3f(top_w/2, 0, h)
    glVertex3f(-top_w/2, 0, h)
    # Back top
    glVertex3f(-top_w/2, -20, h-40)
    glVertex3f(top_w/2, -20, h-40)
    glVertex3f(top_w/2, -20, h)
    glVertex3f(-top_w/2, -20, h)
    # Connect top sides
    glVertex3f(-top_w/2, 0, h-40)
    glVertex3f(-top_w/2, -20, h-40)
    glVertex3f(-top_w/2, -20, h)
    glVertex3f(-top_w/2, 0, h)
    
    glVertex3f(top_w/2, 0, h-40)
    glVertex3f(top_w/2, -20, h-40)
    glVertex3f(top_w/2, -20, h)
    glVertex3f(top_w/2, 0, h)
    glEnd()
    
    # Draw orange main dress
    glColor3f(1.0, 0.5, 0.0) 
    glBegin(GL_QUADS)
    # Front
    glVertex3f(-base_w/2, 0, 0)
    glVertex3f(base_w/2, 0, 0)
    glVertex3f(top_w/2, 0, h-40) 
    glVertex3f(-top_w/2, 0, h-40)
    # Back
    glVertex3f(-base_w/2, -20, 0)
    glVertex3f(base_w/2, -20, 0)
    glVertex3f(top_w/2, -20, h-40)
    glVertex3f(-top_w/2, -20, h-40)
    glEnd()

    # Connect front and back
    glBegin(GL_QUADS)
    glVertex3f(-base_w/2, 0, 0)
    glVertex3f(-base_w/2, -20, 0)
    glVertex3f(-top_w/2, -20, h)
    glVertex3f(-top_w/2, 0, h)
    
    glVertex3f(base_w/2, 0, 0)
    glVertex3f(base_w/2, -20, 0)
    glVertex3f(top_w/2, -20, h)
    glVertex3f(top_w/2, 0, h)
    glEnd()
    
    # Arms (cylinders) positioned behind the doll
    glColor3f(1.0, 0.9, 0.8)  
    
    # Left arm 
    glPushMatrix()
    glTranslatef(-top_w/2, -20, h-20) 
    glRotatef(90, 0, 1, 0)
    glRotatef(180, 1, 0, 0)  
    quad = gluNewQuadric()
    gluCylinder(quad, 12, 12, 50, 12, 1)  
    glPopMatrix()
    
    # Right arm 
    glPushMatrix()
    glTranslatef(top_w/2, -20, h-20) 
    glRotatef(-90, 0, 1, 0)
    glRotatef(180, 1, 0, 0) 
    gluCylinder(quad, 12, 12, 50, 12, 1) 
    glPopMatrix()
    
    # Head with rotation 
    glPushMatrix()
    glTranslatef(0, -10, h+20)
    glRotatef(head_rotation, 0, 0, 1) 
    
    # Base head sphere
    glColor3f(1.0, 0.9, 0.8)
    quad = gluNewQuadric()
    gluSphere(quad, 25, 20, 20)
    
    # FACE FEATURES
    glPushMatrix()
    glTranslatef(0, 26, 0)  

    # Eyes
    glColor3f(0, 0, 0)
    # Left eye
    glPushMatrix()
    glTranslatef(-8, 0, 8)  
    glutSolidSphere(4.5, 8, 8)
    glPopMatrix()
    # Right eye
    glPushMatrix()
    glTranslatef(8, 0, 8)
    glutSolidSphere(4.5, 8, 8)
    glPopMatrix()

    glPopMatrix()  # End face features
    glPopMatrix()  # End head
    glPopMatrix()  # End doll

def draw_simple_human(x, y, scale=1.0, body_color=(0.2, 0.7, 0.2), limb_color=(0.2, 0.2, 0.8), head_color=(1.0, 0.8, 0.6), is_dead=False):
    # Minimal humanoid made 
    glPushMatrix()
    glTranslatef(x, y, 0)
    glScalef(scale, scale, scale)

    # If player is dead, override all colors to black
    if is_dead:
        body_color = (0.8, 0.8, 0.8)
        limb_color = (0.8, 0.8, 0.8)
        head_color = (0.85, 0.85, 0.85)

    # Dimensions (in world units)
    body_w, body_d, body_h = 20, 12, 80
    arm_w, arm_d, arm_h = 8, 8, 60
    leg_w, leg_d, leg_h = 8, 8, 60
    head_r = 14

    # Body (centered on its middle)
    glPushMatrix()
    glColor3f(*body_color)
    glTranslatef(0, 0, body_h * 0.5)
    draw_box(body_w, body_d, body_h)
    glPopMatrix()

    # Head (above body)
    glPushMatrix()
    glColor3f(*head_color)
    glTranslatef(0, 0, body_h + head_r * 1.1)
    quad = gluNewQuadric()
    gluSphere(quad, head_r, 16, 16)
    glPopMatrix()

    # Arms (left & right)
    shoulder_z = body_h * 0.75
    arm_offset_x = (body_w * 0.5) + (arm_w * 0.6)

    # Left arm
    glPushMatrix()
    glColor3f(*limb_color)
    glTranslatef(-arm_offset_x, 0, shoulder_z - arm_h * 0.5)
    draw_box(arm_w, arm_d, arm_h)
    glPopMatrix()

    # Right arm
    glPushMatrix()
    glColor3f(*limb_color)
    glTranslatef(arm_offset_x, 0, shoulder_z - arm_h * 0.5)
    draw_box(arm_w, arm_d, arm_h)
    glPopMatrix()

    glPopMatrix()

def draw_traffic_light():
    #Draw a traffic light in the top-right corner of the screen
    # Save current state
    glPushMatrix()
    
    # Get screen dimensions
    width = glutGet(GLUT_WINDOW_WIDTH)
    height = glutGet(GLUT_WINDOW_HEIGHT)
    
    # Save projection matrix
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, width, 0, height)
    
    # Switch to modelview and save it
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    # Disable depth test for 2D overlay
    glDisable(GL_DEPTH_TEST)
    
    # Position in top-right corner
    glTranslatef(width - 120, height - 180, 0)
    glScalef(0.8, 0.8, 0.8) 
    
    # Traffic light housing (rectangle) 
    glColor3f(0.1, 0.1, 0.1) 
    glBegin(GL_QUADS)
    glVertex2f(-60, 0)
    glVertex2f(60, 0)
    glVertex2f(60, 200)
    glVertex2f(-60, 200)
    glEnd()
    
    # Red light (top)
    glPushMatrix()
    glTranslatef(0, 150, 0) 
    if current_rotation == 0:  
        glColor3f(1.0, 0.0, 0.0) 
    else:
        glColor3f(0.3, 0.0, 0.0)  
    gluDisk(gluNewQuadric(), 0, 30, 20, 1) 
    glPopMatrix()
    
    # Green light (bottom)
    glPushMatrix()
    glTranslatef(0, 50, 0)  
    if current_rotation == 180:  
        glColor3f(0.0, 1.0, 0.0)
    else:
        glColor3f(0.0, 0.3, 0.0)  
    gluDisk(gluNewQuadric(), 0, 30, 20, 1) 
    glPopMatrix()
    
    # Re-enable depth test
    glEnable(GL_DEPTH_TEST)
    
    # Restore matrices in reverse order
    glPopMatrix() 
    glMatrixMode(GL_PROJECTION)
    glPopMatrix() 
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()  

# -------------------- Camera --------------------

def setupCamera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    width = glutGet(GLUT_WINDOW_WIDTH)
    height = glutGet(GLUT_WINDOW_HEIGHT)
    aspect = width / float(height) if height != 0 else 1.0
    gluPerspective(fovY, aspect, 0.1, 3000)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    global camTheta, camRadius, camHeight
    rad = math.radians(camTheta)
    x = camRadius * math.cos(rad)
    y = camRadius * math.sin(rad)
    z = camHeight
    gluLookAt(x, y, z, 0, 0, 0, 0, 0, 1)

# -------------------- Input --------------------

def specialKeyListener(key, x, y):
    global keys_pressed
    if key == GLUT_KEY_LEFT:
        keys_pressed['left'] = True
    elif key == GLUT_KEY_RIGHT:
        keys_pressed['right'] = True
    elif key == GLUT_KEY_UP:
        keys_pressed['up'] = True
    elif key == GLUT_KEY_DOWN:
        keys_pressed['down'] = True

def specialKeyUpListener(key, x, y):
    global keys_pressed
    if key == GLUT_KEY_LEFT:
        keys_pressed['left'] = False
    elif key == GLUT_KEY_RIGHT:
        keys_pressed['right'] = False
    elif key == GLUT_KEY_UP:
        keys_pressed['up'] = False
    elif key == GLUT_KEY_DOWN:
        keys_pressed['down'] = False

def keyboardListener(key, x, y):
    global keys_pressed
    key = key.decode('utf-8').lower() if isinstance(key, bytes) else key.lower()
    
    # Player 2 controls (WASD)
    if key in ['w', 's', 'a', 'd']:
        keys_pressed[key] = True
    # Player 1 controls (IJKL)
    elif key in ['i', 'k', 'j', 'l']:
        keys_pressed[key] = True

    # Reset game with 'r' key
    if key == 'r':
        reset_game()
        print("Game reset!")
        return

def keyboardUpListener(key, x, y):
    global keys_pressed
    key = key.decode('utf-8').lower() if isinstance(key, bytes) else key.lower()
    
    # Player 2 controls (WASD)
    if key in ['w', 's', 'a', 'd']:
        keys_pressed[key] = False
    # Player 1 controls (IJKL)
    elif key in ['i', 'k', 'j', 'l']:
        keys_pressed[key] = False

# Update player positions based on key states
def updatePlayerPositions():
    global player1_x, player1_y, player2_x, player2_y, camTheta, camHeight
    
    if game_over:
        return
    
    # Only allow movement if players are alive
    if not player1_dead:
        # Player 1 movement (IJKL) - using player1_speed
        if keys_pressed['k'] and player1_y < GRID_LENGTH - WALL_GAP:
            player1_y += player1_speed
        if keys_pressed['i'] and player1_y > -GRID_LENGTH + WALL_GAP:
            player1_y -= player1_speed
        if keys_pressed['l'] and player1_x > -GRID_LENGTH + WALL_GAP:
            player1_x -= player1_speed
        if keys_pressed['j'] and player1_x < GRID_LENGTH - WALL_GAP:
            player1_x += player1_speed

    if not player2_dead:
        # Player 2 movement (WASD) - using player2_speed
        if keys_pressed['s'] and player2_y < GRID_LENGTH - WALL_GAP:
            player2_y += player2_speed
        if keys_pressed['w'] and player2_y > -GRID_LENGTH + WALL_GAP:
            player2_y -= player2_speed
        if keys_pressed['d'] and player2_x > -GRID_LENGTH + WALL_GAP:
            player2_x -= player2_speed
        if keys_pressed['a'] and player2_x < GRID_LENGTH - WALL_GAP:
            player2_x += player2_speed
    
    # NEW: Update safe zone status
    update_safe_zone_status()
    
    # Check coin collisions for both players
    if not player1_dead:
        check_coin_collision(player1_x, player1_y, 1)
    if not player2_dead:
        check_coin_collision(player2_x, player2_y, 2)
    
    # Check finish line
    check_finish_line()

    # Camera controls (Arrow keys)
    if keys_pressed['left']:
        camTheta += 3.0
    if keys_pressed['right']:
        camTheta -= 3.0
    if keys_pressed['up']:
        camHeight += 20.0
    if keys_pressed['down']:
        camHeight -= 20.0

def update_doll_rotation():
    if game_over:
        return
    global doll_head_rotation, last_rotation_time, rotation_interval
    global target_rotation, current_rotation
    
    current_time = time.time()
    
    # Check if it's time to start a new rotation (only when she's not currently rotating)
    if current_rotation == target_rotation and current_time - last_rotation_time > rotation_interval:
        # Randomly decide to rotate or not
        if random.random() < 0.7: 
            if target_rotation == 180:
                target_rotation = 0  # Turn to face players
                # When facing players (0°)
                rotation_interval = random.uniform(4, 10)
                print("Doll turning to face players (RED LIGHT!)")
            else:
                target_rotation = 180  # Turn away from players
                # When facing away (180°)
                rotation_interval = random.uniform(4, 10)
                print("Doll turning away from players (GREEN LIGHT)")
        else:
            # If not rotating, set a shorter wait time to check again
            rotation_interval = random.uniform(2, 4)
        
        last_rotation_time = current_time
    
    # Smooth rotation towards target
    if abs(current_rotation - target_rotation) > 1:
        if current_rotation < target_rotation:
            current_rotation += rotation_speed
        else:
            current_rotation -= rotation_speed
    else:
        current_rotation = target_rotation
    
    # Update the actual head rotation
    doll_head_rotation = current_rotation

# Display
def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    width = glutGet(GLUT_WINDOW_WIDTH)
    height = glutGet(GLUT_WINDOW_HEIGHT)
    glViewport(0, 0, width, height)

    # Update game timer
    update_timer()
    
    # Update blood particles
    update_blood_particles()
    
    # Update bullets
    update_bullets()

    # Update player positions based on key states
    updatePlayerPositions()
    
    # Check for movement during red light (and shoot bullets)
    check_movement_during_red_light()

    setupCamera()
    drawGridAndBounds()
 
    # Update doll rotation
    update_doll_rotation()

    # Draw the doll
    draw_doll(doll_x, 0, doll_y, doll_head_rotation)
    
    # Draw traffic light
    draw_traffic_light()

    # Draw gold coins
    draw_coins()
    
    # Draw bullets
    draw_bullets()
    
    # Draw blood particles
    draw_blood_particles()

    # Two simple players with dynamic positions
    # Player A (green body / blue limbs) - controlled by WASD
    draw_simple_human(player1_x, player1_y, scale=1.2,
                      body_color=(0.2, 0.7, 0.2),
                      limb_color=(0.2, 0.2, 0.8),
                      head_color=(1.0, 0.8, 0.6),
                      is_dead=player1_dead)

    # Player B (purple body / gray limbs) - controlled by IJKL
    draw_simple_human(player2_x, player2_y, scale=1.2,
                      body_color=(0.5, 0.2, 0.7),
                      limb_color=(0.5, 0.5, 0.5),
                      head_color=(1.0, 0.8, 0.6),
                      is_dead=player2_dead)

    # Draw UI
    draw_ui()

    glutSwapBuffers()

# Main 
def main():
    # Initialize the game
    reset_game()
    
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"Red Light Green Light - Enhanced Safe Zone")

    glutDisplayFunc(showScreen)
    glutSpecialFunc(specialKeyListener)
    glutSpecialUpFunc(specialKeyUpListener)
    glutKeyboardFunc(keyboardListener)
    glutKeyboardUpFunc(keyboardUpListener)
    glutIdleFunc(showScreen)

    # Basic GL state
    glEnable(GL_DEPTH_TEST)
    glShadeModel(GL_SMOOTH)

    print("=== RED LIGHT GREEN LIGHT - ENHANCED SAFE ZONE VERSION ===")
    print("GOAL: Collect 5 coins and reach the WHITE finish line within 45 seconds!")
    print("NEW FEATURE: Safe zone immunity system!")
    print("")
    print("Controls:")
    print("Player 1 (Green): W/A/S/D keys")
    print("Player 2 (Purple): I/J/K/L keys")
    print("Camera: Arrow keys for rotation, Up/Down for height")
    print("Press 'R' to reset the game")
    print("")
    print("SAFE ZONE RULES:")
    print("- Cross finish line with 5+ coins = Enter SAFE ZONE")
    print("- In safe zone: RED LIGHT rules don't apply (can move freely)")
    print("- Leave safe zone: RED LIGHT rules apply again")
    print("- Green tinted area behind finish line = Safe zone")
    print("")
    print("DEATH CONDITIONS:")
    print("- Move during RED LIGHT (outside safe zone) => Get shot => DIE")
    print("- Reach finish line without 5 coins => DIE")
    print("- Don't reach finish line within 45 seconds => DIE")
    print("")
    print("WIN CONDITION:")
    print("- Collect exactly 5 coins")
    print("- Reach the WHITE finish line")
    print("- Within 45 seconds")
    print("- Follow red light/green light rules (unless in safe zone)")
    print("")
    print("RED LIGHT = STOP MOVING (unless in safe zone)!")
    print("GREEN LIGHT = MOVE QUICKLY!")
    print("")
    print("Strategic note: You can venture back into the playing field")
    print("from the safe zone to help other players or collect more coins,")
    print("but you'll lose immunity until you return to the safe zone!")
    print("")
    print("Good luck... you'll need it.")

    glutMainLoop()

if __name__ == "__main__":
    main()
