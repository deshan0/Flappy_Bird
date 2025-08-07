"""
Flappy Bird AI Training with NEAT Algorithm

An AI training project where neural networks learn to play Flappy Bird using 
the NEAT (NeuroEvolution of Augmenting Topologies) algorithm.

Features:
- Multiple bird AI agents evolving simultaneously
- Dynamic difficulty adjustment (speed and gap size)
- Weather effects (rain, snow, normal)
- Oscillating pipes for added challenge
- Performance statistics tracking

Author: [Deshan Thrimanna]
Date: [07-08-2025]
Version: 2.0
"""

# === IMPORTS ===
import pygame
import random
import os
import time
import neat
import visualize
import pickle
import math

# === INITIALIZATION ===
pygame.font.init()

# === GAME WINDOW SETTINGS ===
WIN_WIDTH = 500
WIN_HEIGHT = 800
FLOOR = 730

# === PIPE MECHANICS ===
PIPE_OSCILLATION = False  # Global toggle for pipe movement
OSCILLATION_SPEED = 0.04  # How fast pipes oscillate
OSCILLATION_AMPLITUDE = 30  # How far up/down pipes move (pixels)

# === UI BUTTON SETTINGS ===
BUTTON_WIDTH = 90
BUTTON_HEIGHT = 30
BUTTON_X = WIN_WIDTH - BUTTON_WIDTH - 15
BUTTON_Y = 100

# === WEATHER SYSTEM ===
WEATHER_EFFECTS = True
WEATHER_BUTTON_WIDTH = 90
WEATHER_BUTTON_HEIGHT = 25
WEATHER_BUTTON_X = WIN_WIDTH - WEATHER_BUTTON_WIDTH - 15
WEATHER_BUTTON_Y = BUTTON_Y + BUTTON_HEIGHT + 5

# === VISUALIZATION SETTINGS ===
DRAW_LINES = False  # Show AI vision lines to pipes

# === FONTS ===
STAT_FONT = pygame.font.SysFont("comicsans", 50)
END_FONT = pygame.font.SysFont("comicsans", 70)

# === PYGAME SETUP ===
WIN = pygame.display.set_mode((WIN_WIDTH, WIN_HEIGHT))
pygame.display.set_caption("Flappy Bird AI - NEAT Algorithm")

# === LOAD GAME ASSETS ===
pipe_img = pygame.transform.scale2x(pygame.image.load(os.path.join("imgs", "pipe.png")).convert_alpha())
bg_img = pygame.transform.scale(pygame.image.load(os.path.join("imgs", "bg.png")).convert_alpha(), (600, 900))
bird_images = [pygame.transform.scale2x(pygame.image.load(os.path.join("imgs", "bird" + str(x) + ".png"))) for x in range(1, 4)]
base_img = pygame.transform.scale2x(pygame.image.load(os.path.join("imgs", "base.png")).convert_alpha())

# === GLOBAL VARIABLES ===
gen = 0  # Current generation counter


# === CLASSES ===

class Weather:
    """
    Handles dynamic weather effects in the game.
    
    Creates visual weather effects like rain and snow that add atmosphere
    to the game without affecting AI performance.
    
    Attributes:
        particles (list): List of weather particles (rain/snow)
        weather_type (str): Current weather type ('normal', 'rain', 'snow')
    """
    
    def __init__(self):
        """Initialize weather system with normal conditions."""
        self.particles = []
        self.weather_type = 'normal'
        
    def update(self, frame_count):
        """
        Update weather conditions and particles.
        
        Changes weather every 30 seconds and updates particle positions.
        
        Args:
            frame_count (int): Current game frame for timing weather changes
        """
        # Change weather every 30 seconds (900 frames at 30 FPS)
        if frame_count % 900 == 0:
            self.weather_type = random.choice(['normal', 'rain', 'snow'])
            
        if self.weather_type == 'rain':
            self.add_rain()
        elif self.weather_type == 'snow':
            self.add_snow()
            
    def add_rain(self):
        """Add new rain particles to the scene."""
        if random.randint(1, 3) == 1:  # 33% chance each frame
            self.particles.append({
                'x': random.randint(0, WIN_WIDTH),
                'y': -10,
                'type': 'rain',
                'speed': random.randint(8, 15),
                'length': random.randint(8, 15)
            })
    
    def add_snow(self):
        """Add new snow particles to the scene."""
        if random.randint(1, 5) == 1:  # 20% chance each frame
            self.particles.append({
                'x': random.randint(0, WIN_WIDTH),
                'y': -10,
                'type': 'snow',
                'speed': random.randint(2, 5),
                'size': random.randint(3, 8),
                'drift': random.uniform(-1, 1)  # Horizontal drift
            })
            
    def draw(self, win):
        """
        Draw weather effects on the game window.
        
        Args:
            win (pygame.Surface): Game window surface
        """
        for particle in self.particles[:]:  # Use slice copy to avoid modification during iteration
            if particle['type'] == 'rain':
                # Draw rain as blue lines
                start_pos = (particle['x'], particle['y'])
                end_pos = (particle['x'] + 2, particle['y'] + particle['length'])
                pygame.draw.line(win, (150, 200, 255), start_pos, end_pos, 2)
                particle['y'] += particle['speed']
                
            elif particle['type'] == 'snow':
                # Draw snow as white circles
                pygame.draw.circle(win, (255, 255, 255), 
                                 (int(particle['x']), int(particle['y'])), 
                                 particle['size'])
                particle['y'] += particle['speed']
                particle['x'] += particle['drift']
            
            # Remove particles that have fallen off screen
            if particle['y'] > WIN_HEIGHT:
                self.particles.remove(particle)
            # Remove snow that drifted off screen horizontally
            elif particle['type'] == 'snow' and (particle['x'] < -10 or particle['x'] > WIN_WIDTH + 10):
                self.particles.remove(particle)


class Bird:
    """
    Represents a single bird AI agent.
    
    Handles bird physics, animation, and collision detection.
    Each bird is controlled by a neural network.
    
    Attributes:
        MAX_ROTATION (int): Maximum upward tilt angle
        IMGS (list): Bird animation frames
        ROT_VEL (int): Rotation velocity when diving
        ANIMATION_TIME (int): Frames per animation frame
    """
    
    MAX_ROTATION = 25
    IMGS = bird_images
    ROT_VEL = 20
    ANIMATION_TIME = 5

    def __init__(self, x, y):
        """
        Initialize a bird at the given position.
        
        Args:
            x (int): Starting X coordinate
            y (int): Starting Y coordinate
        """
        self.x = x
        self.y = y
        self.tilt = 0  # Degrees to tilt
        self.tick_count = 0
        self.vel = 0
        self.height = self.y
        self.img_count = 0
        self.img = self.IMGS[0]

    def jump(self):
        """Make the bird jump by applying upward velocity."""
        self.vel = -10.5
        self.tick_count = 0
        self.height = self.y

    def move(self):
        """Update bird position based on physics simulation."""
        self.tick_count += 1

        # Calculate displacement using physics equation
        displacement = self.vel * (self.tick_count) + 0.5 * (3) * (self.tick_count) ** 2

        # Apply terminal velocity
        if displacement >= 16:
            displacement = (displacement / abs(displacement)) * 16

        if displacement < 0:
            displacement -= 2

        self.y = self.y + displacement

        # Update bird tilt based on movement direction
        if displacement < 0 or self.y < self.height + 50:  # Tilt up
            if self.tilt < self.MAX_ROTATION:
                self.tilt = self.MAX_ROTATION
        else:  # Tilt down
            if self.tilt > -90:
                self.tilt -= self.ROT_VEL

    def draw(self, win):
        """
        Draw the bird with animation and rotation.
        
        Args:
            win (pygame.Surface): Game window surface
        """
        self.img_count += 1

        # Cycle through animation frames
        if self.img_count <= self.ANIMATION_TIME:
            self.img = self.IMGS[0]
        elif self.img_count <= self.ANIMATION_TIME * 2:
            self.img = self.IMGS[1]
        elif self.img_count <= self.ANIMATION_TIME * 3:
            self.img = self.IMGS[2]
        elif self.img_count <= self.ANIMATION_TIME * 4:
            self.img = self.IMGS[1]
        elif self.img_count == self.ANIMATION_TIME * 4 + 1:
            self.img = self.IMGS[0]
            self.img_count = 0

        # Stop flapping when diving
        if self.tilt <= -80:
            self.img = self.IMGS[1]
            self.img_count = self.ANIMATION_TIME * 2

        # Draw rotated bird
        blitRotateCenter(win, self.img, (self.x, self.y), self.tilt)

    def get_mask(self):
        """
        Get collision mask for pixel-perfect collision detection.
        
        Returns:
            pygame.mask.Mask: Collision mask for current bird sprite
        """
        return pygame.mask.from_surface(self.img)


class Pipe:
    """
    Represents pipe obstacles in the game.
    
    Handles pipe movement, gap positioning, collision detection,
    and dynamic difficulty scaling based on AI performance.
    
    Class Attributes:
        BASE_GAP (int): Default gap size between pipes
        GAP (int): Current gap size (adjusted by difficulty)
        BASE_VEL (int): Default pipe movement speed
        VEL (int): Current movement speed (adjusted by difficulty)
    """
    
    BASE_GAP = 200
    GAP = 200
    BASE_VEL = 5
    VEL = 5

    def __init__(self, x):
        """
        Initialize a pipe at the given X position.
        
        Args:
            x (int): X coordinate for pipe placement
        """
        self.x = x
        self.height = 0
        self.base_height = 0  # Original height for oscillation reference
        self.oscillation_offset = 0
        self.time_offset = random.uniform(0, 6.28)  # Random phase for each pipe
        self.smooth_offset = 0  # For smooth oscillation interpolation

        self.top = 0
        self.bottom = 0

        self.PIPE_TOP = pygame.transform.flip(pipe_img, False, True)
        self.PIPE_BOTTOM = pipe_img

        self.passed = False
        self.set_height()

    @classmethod
    def update_difficulty(cls, score):
        """
        Update pipe difficulty based on current score.
        
        Increases speed and decreases gap size as AI improves.
        
        Args:
            score (int): Current game score
        """
        # Update velocity based on score
        if score >= 50:
            cls.VEL = cls.BASE_VEL + 6
        elif score >= 40:
            cls.VEL = cls.BASE_VEL + 5
        elif score >= 30:
            cls.VEL = cls.BASE_VEL + 4
        elif score >= 20:
            cls.VEL = cls.BASE_VEL + 3
        elif score >= 15:
            cls.VEL = cls.BASE_VEL + 2
        elif score >= 10:
            cls.VEL = cls.BASE_VEL + 1
        elif score >= 5:
            cls.VEL = cls.BASE_VEL + 0.5
        else:
            cls.VEL = cls.BASE_VEL

        # Update gap based on score with randomization
        if score >= 40:
            gap_variation = random.randint(-80, -40)  # 120-160 gap
        elif score >= 30:
            gap_variation = random.randint(-60, -20)  # 140-180 gap
        elif score >= 20:
            gap_variation = random.randint(-40, 20)   # 160-220 gap
        elif score >= 10:
            gap_variation = random.randint(-20, 30)   # 180-230 gap
        elif score >= 5:
            gap_variation = random.randint(-10, 40)   # 190-240 gap
        else:
            gap_variation = random.randint(0, 50)     # 200-250 gap
        
        cls.GAP = max(120, cls.BASE_GAP + gap_variation)

    def set_height(self):
        """Set the height of the pipe gap from the top of the screen."""
        self.height = random.randrange(180, 320)
        self.base_height = self.height
        self.update_positions()

    def update_positions(self):
        """Update top and bottom positions based on current height and oscillation."""
        current_height = self.base_height + self.smooth_offset
        self.height = current_height
        self.top = current_height - self.PIPE_TOP.get_height()
        self.bottom = current_height + self.GAP

    def move(self, frame_count=0):
        """
        Move pipe leftward and handle oscillation.
        
        Args:
            frame_count (int): Current frame for oscillation calculation
        """
        # Horizontal movement
        self.x -= self.VEL
        
        # Vertical oscillation if enabled
        if PIPE_OSCILLATION:
            # Calculate target oscillation offset using sine wave
            target_offset = math.sin(frame_count * OSCILLATION_SPEED + self.time_offset) * OSCILLATION_AMPLITUDE
            
            # Smooth interpolation for less jerky movement
            interpolation_factor = 0.15
            self.smooth_offset += (target_offset - self.smooth_offset) * interpolation_factor
            
            self.update_positions()

    def draw(self, win):
        """
        Draw the pipe on the game window.
        
        Args:
            win (pygame.Surface): Game window surface
        """
        win.blit(self.PIPE_TOP, (self.x, self.top))
        win.blit(self.PIPE_BOTTOM, (self.x, self.bottom))

    def collide(self, bird, win):
        """
        Check collision between pipe and bird using pixel-perfect detection.
        
        Args:
            bird (Bird): Bird object to check collision with
            win (pygame.Surface): Game window surface
            
        Returns:
            bool: True if collision detected, False otherwise
        """
        bird_mask = bird.get_mask()
        top_mask = pygame.mask.from_surface(self.PIPE_TOP)
        bottom_mask = pygame.mask.from_surface(self.PIPE_BOTTOM)
        
        top_offset = (self.x - bird.x, self.top - round(bird.y))
        bottom_offset = (self.x - bird.x, self.bottom - round(bird.y))

        b_point = bird_mask.overlap(bottom_mask, bottom_offset)
        t_point = bird_mask.overlap(top_mask, top_offset)

        return bool(b_point or t_point)


class Base:
    """
    Represents the moving ground/base of the game.
    
    Creates an infinitely scrolling ground effect that matches pipe speed.
    
    Class Attributes:
        BASE_VEL (int): Default base movement speed
        VEL (int): Current movement speed (matches pipe speed)
        WIDTH (int): Width of base image
        IMG (pygame.Surface): Base image surface
    """
    
    BASE_VEL = 5
    VEL = 5
    WIDTH = base_img.get_width()
    IMG = base_img

    def __init__(self, y):
        """
        Initialize the base at given Y position.
        
        Args:
            y (int): Y coordinate for base placement
        """
        self.y = y
        self.x1 = 0
        self.x2 = self.WIDTH

    @classmethod
    def update_velocity(cls, score):
        """
        Update base movement speed to match pipe velocity.
        
        Args:
            score (int): Current game score
        """
        cls.VEL = Pipe.VEL

    def move(self):
        """Move the base leftward to create scrolling effect."""
        self.x1 -= self.VEL
        self.x2 -= self.VEL
        
        if self.x1 + self.WIDTH < 0:
            self.x1 = self.x2 + self.WIDTH

        if self.x2 + self.WIDTH < 0:
            self.x2 = self.x1 + self.WIDTH

    def draw(self, win):
        """
        Draw the base using two images for seamless scrolling.
        
        Args:
            win (pygame.Surface): Game window surface
        """
        win.blit(self.IMG, (self.x1, self.y))
        win.blit(self.IMG, (self.x2, self.y))


# === UTILITY FUNCTIONS ===

def draw_toggle_button(win):
    """
    Draw the oscillation toggle button.
    
    Args:
        win (pygame.Surface): Game window surface
    """
    button_color = (100, 200, 100) if PIPE_OSCILLATION else (200, 100, 100)
    text_color = (255, 255, 255)
    border_color = (50, 50, 50)
    
    pygame.draw.rect(win, button_color, (BUTTON_X, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT))
    pygame.draw.rect(win, border_color, (BUTTON_X, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT), 2)
    
    font = pygame.font.SysFont("comicsans", 16)
    text = "Osc: ON" if PIPE_OSCILLATION else "Osc: OFF"
    text_surface = font.render(text, True, text_color)
    text_rect = text_surface.get_rect()
    text_x = BUTTON_X + (BUTTON_WIDTH - text_rect.width) // 2
    text_y = BUTTON_Y + (BUTTON_HEIGHT - text_rect.height) // 2
    win.blit(text_surface, (text_x, text_y))


def handle_button_click(mouse_pos):
    """
    Handle clicks on the oscillation toggle button.
    
    Args:
        mouse_pos (tuple): Mouse click position (x, y)
        
    Returns:
        bool: True if button was clicked
    """
    global PIPE_OSCILLATION
    
    mouse_x, mouse_y = mouse_pos
    if (BUTTON_X <= mouse_x <= BUTTON_X + BUTTON_WIDTH and 
        BUTTON_Y <= mouse_y <= BUTTON_Y + BUTTON_HEIGHT):
        PIPE_OSCILLATION = not PIPE_OSCILLATION
        return True
    return False


def draw_weather_button(win, weather):
    """
    Draw the weather control button.
    
    Args:
        win (pygame.Surface): Game window surface
        weather (Weather): Weather system object
    """
    weather_colors = {
        'normal': (100, 100, 100),
        'rain': (100, 150, 255),
        'snow': (200, 200, 255)
    }
    
    button_color = weather_colors.get(weather.weather_type, (100, 100, 100))
    text_color = (255, 255, 255)
    border_color = (50, 50, 50)
    
    pygame.draw.rect(win, button_color, 
                    (WEATHER_BUTTON_X, WEATHER_BUTTON_Y, WEATHER_BUTTON_WIDTH, WEATHER_BUTTON_HEIGHT))
    pygame.draw.rect(win, border_color, 
                    (WEATHER_BUTTON_X, WEATHER_BUTTON_Y, WEATHER_BUTTON_WIDTH, WEATHER_BUTTON_HEIGHT), 2)
    
    font = pygame.font.SysFont("comicsans", 14)
    text = weather.weather_type.upper()
    text_surface = font.render(text, True, text_color)
    text_rect = text_surface.get_rect()
    text_x = WEATHER_BUTTON_X + (WEATHER_BUTTON_WIDTH - text_rect.width) // 2
    text_y = WEATHER_BUTTON_Y + (WEATHER_BUTTON_HEIGHT - text_rect.height) // 2
    win.blit(text_surface, (text_x, text_y))


def handle_weather_button_click(mouse_pos, weather):
    """
    Handle clicks on the weather button.
    
    Args:
        mouse_pos (tuple): Mouse click position (x, y)
        weather (Weather): Weather system object
        
    Returns:
        bool: True if button was clicked
    """
    mouse_x, mouse_y = mouse_pos
    if (WEATHER_BUTTON_X <= mouse_x <= WEATHER_BUTTON_X + WEATHER_BUTTON_WIDTH and 
        WEATHER_BUTTON_Y <= mouse_y <= WEATHER_BUTTON_Y + WEATHER_BUTTON_HEIGHT):
        
        # Cycle through weather types
        weather_types = ['normal', 'rain', 'snow']
        current_index = weather_types.index(weather.weather_type)
        next_index = (current_index + 1) % len(weather_types)
        weather.weather_type = weather_types[next_index]
        
        # Clear existing particles when changing weather
        weather.particles.clear()
        
        return True
    return False


def blitRotateCenter(surf, image, topleft, angle):
    """
    Rotate a surface and blit it to the window.
    
    Args:
        surf (pygame.Surface): The surface to blit to
        image (pygame.Surface): The image surface to rotate
        topleft (tuple): The top left position of the image
        angle (float): Rotation angle in degrees
    """
    rotated_image = pygame.transform.rotate(image, angle)
    new_rect = rotated_image.get_rect(center=image.get_rect(topleft=topleft).center)
    surf.blit(rotated_image, new_rect.topleft)


def draw_window(win, birds, pipes, base, score, gen, pipe_ind, weather):
    """
    Main drawing function for the game window.
    
    Args:
        win (pygame.Surface): Game window surface
        birds (list): List of Bird objects
        pipes (list): List of Pipe objects
        base (Base): Base object
        score (int): Current score
        gen (int): Current generation
        pipe_ind (int): Index of nearest pipe
        weather (Weather): Weather system object
    """
    if gen == 0:
        gen = 1
    
    # Draw background
    win.blit(bg_img, (0, 0))

    # Draw weather effects (behind everything)
    if WEATHER_EFFECTS:
        weather.draw(win)

    # Draw pipes
    for pipe in pipes:
        pipe.draw(win)

    # Draw base
    base.draw(win)
    
    # Draw birds and AI vision lines
    for bird in birds:
        # Draw AI vision lines if enabled
        if DRAW_LINES:
            try:
                bird_center_x = bird.x + bird.img.get_width() / 2
                bird_center_y = bird.y + bird.img.get_height() / 2
                pipe_center_x = pipes[pipe_ind].x + pipes[pipe_ind].PIPE_TOP.get_width() / 2
                
                # Line to top pipe
                pygame.draw.line(win, (255, 0, 0), 
                               (bird_center_x, bird_center_y), 
                               (pipe_center_x, pipes[pipe_ind].height), 5)
                # Line to bottom pipe
                pygame.draw.line(win, (255, 0, 0), 
                               (bird_center_x, bird_center_y), 
                               (pipe_center_x, pipes[pipe_ind].bottom), 5)
            except:
                pass
        
        bird.draw(win)

    # Draw UI elements
    score_label = STAT_FONT.render("Score: " + str(score), 1, (255, 255, 255))
    win.blit(score_label, (WIN_WIDTH - score_label.get_width() - 15, 10))

    gen_label = STAT_FONT.render("Gens: " + str(gen - 1), 1, (255, 255, 255))
    win.blit(gen_label, (10, 10))

    alive_label = STAT_FONT.render("Alive: " + str(len(birds)), 1, (255, 255, 255))
    win.blit(alive_label, (10, 50))

    speed_label = STAT_FONT.render("Speed: " + str(round(Pipe.VEL, 1)), 1, (255, 255, 255))
    win.blit(speed_label, (10, 90))

    gap_label = STAT_FONT.render("Gap: " + str(Pipe.GAP), 1, (255, 255, 255))
    win.blit(gap_label, (10, 130))

    # Draw control buttons
    draw_toggle_button(win)
    
    if WEATHER_EFFECTS:
        draw_weather_button(win, weather)

    pygame.display.update()


# === NEAT ALGORITHM FUNCTIONS ===

def eval_genomes(genomes, config):
    """
    Evaluate all genomes in the current generation.
    
    This is the main function called by NEAT to test each neural network.
    Runs the game simulation and assigns fitness scores based on performance.
    
    Args:
        genomes (list): List of (genome_id, genome) tuples
        config (neat.Config): NEAT configuration object
    """
    global WIN, gen
    win = WIN
    gen += 1

    # Initialize neural networks, birds, and genomes
    nets = []
    birds = []
    ge = []

    for genome_id, genome in genomes:
        genome.fitness = 0
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        nets.append(net)
        birds.append(Bird(230, 350))
        ge.append(genome)

    # Initialize game objects
    base = Base(FLOOR)
    pipes = [Pipe(700)]
    score = 0
    frame_count = 0
    weather = Weather()

    clock = pygame.time.Clock()
    run = True
    
    while run and len(birds) > 0:
        clock.tick(30)
        frame_count += 1

        # Update weather system
        if WEATHER_EFFECTS:
            weather.update(frame_count)

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                pygame.quit()
                quit()
                break
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left mouse button
                    handle_button_click(event.pos)
                    if WEATHER_EFFECTS:
                        handle_weather_button_click(event.pos, weather)

        # Determine which pipe to use for neural network input
        pipe_ind = 0
        if len(birds) > 0:
            if len(pipes) > 1 and birds[0].x > pipes[0].x + pipes[0].PIPE_TOP.get_width():
                pipe_ind = 1

        # Process each bird with its neural network
        for x, bird in enumerate(birds):
            ge[x].fitness += 0.1  # Reward for staying alive
            bird.move()

            # Get neural network decision
            output = nets[birds.index(bird)].activate((
                bird.y, 
                abs(bird.y - pipes[pipe_ind].height), 
                abs(bird.y - pipes[pipe_ind].bottom)
            ))

            if output[0] > 0.5:
                bird.jump()

        # Move game objects
        base.move()

        rem = []
        add_pipe = False
        for pipe in pipes:
            pipe.move(frame_count)
            
            # Check for collisions
            for bird in birds:
                if pipe.collide(bird, win):
                    ge[birds.index(bird)].fitness -= 1  # Penalty for collision
                    nets.pop(birds.index(bird))
                    ge.pop(birds.index(bird))
                    birds.pop(birds.index(bird))

            # Remove pipes that have moved off screen
            if pipe.x + pipe.PIPE_TOP.get_width() < 0:
                rem.append(pipe)

            # Add new pipe when bird passes current pipe
            if not pipe.passed and pipe.x < bird.x:
                pipe.passed = True
                add_pipe = True

        # Handle pipe scoring and difficulty updates
        if add_pipe:
            score += 1
            Pipe.update_difficulty(score)
            Base.update_velocity(score)
            
            # Reward all surviving birds for passing pipe
            for genome in ge:
                genome.fitness += 5
                
            pipes.append(Pipe(WIN_WIDTH))

        # Remove old pipes
        for r in rem:
            pipes.remove(r)

        # Remove birds that hit the ground or flew too high
        for bird in birds:
            if bird.y + bird.img.get_height() - 10 >= FLOOR or bird.y < -50:
                nets.pop(birds.index(bird))
                ge.pop(birds.index(bird))
                birds.pop(birds.index(bird))

        # Draw everything
        draw_window(WIN, birds, pipes, base, score, gen, pipe_ind, weather)


def run(config_file):
    """
    Run the NEAT algorithm with the given configuration.
    
    Args:
        config_file (str): Path to NEAT configuration file
    """
    config = neat.config.Config(neat.DefaultGenome, neat.DefaultReproduction,
                                neat.DefaultSpeciesSet, neat.DefaultStagnation,
                                config_file)

    # Create the population
    p = neat.Population(config)

    # Add reporters for progress tracking
    p.add_reporter(neat.StdOutReporter(True))
    stats = neat.StatisticsReporter()
    p.add_reporter(stats)

    # Run for up to 50 generations
    winner = p.run(eval_genomes, 50)

    # Display final results
    print('\nBest genome:\n{!s}'.format(winner))


# === MAIN EXECUTION ===
if __name__ == '__main__':
    """Main entry point for the application."""
    # Determine path to configuration file
    local_dir = os.path.dirname(__file__)
    config_path = os.path.join(local_dir, 'config-feedforward.txt')
    run(config_path)