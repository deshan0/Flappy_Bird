"""
The classic game of flappy bird. Make with python
and pygame. Features pixel perfect collision using masks :o

Date Modified:  Jul 30, 2019
Author: Tech With Tim
Estimated Work Time: 5 hours (1 just for that damn collision)
"""
import pygame
import random
import os
import time
import neat
import visualize
import pickle
import math
pygame.font.init()  # init font

WIN_WIDTH = 500
WIN_HEIGHT = 800
FLOOR = 730
PIPE_OSCILLATION = False  # Global toggle for pipe movement
OSCILLATION_SPEED = 0.04  # How fast pipes oscillate
OSCILLATION_AMPLITUDE = 30  # How far up/down pipes move (pixels)
BUTTON_WIDTH = 90
BUTTON_HEIGHT = 30
BUTTON_X = WIN_WIDTH - BUTTON_WIDTH - 15
BUTTON_Y = 100  # Below the score

WEATHER_EFFECTS = True
WEATHER_BUTTON_WIDTH = 90  # Same width as oscillation button
WEATHER_BUTTON_HEIGHT = 25  # Slightly smaller height
WEATHER_BUTTON_X = WIN_WIDTH - WEATHER_BUTTON_WIDTH - 15  # Same X as oscillation button
WEATHER_BUTTON_Y = BUTTON_Y + BUTTON_HEIGHT + 5  # Just below oscillation button with 5px gap

STAT_FONT = pygame.font.SysFont("comicsans", 50)
END_FONT = pygame.font.SysFont("comicsans", 70)
DRAW_LINES = False

WIN = pygame.display.set_mode((WIN_WIDTH, WIN_HEIGHT))
pygame.display.set_caption("Flappy Bird")

pipe_img = pygame.transform.scale2x(pygame.image.load(os.path.join("imgs","pipe.png")).convert_alpha())
bg_img = pygame.transform.scale(pygame.image.load(os.path.join("imgs","bg.png")).convert_alpha(), (600, 900))
bird_images = [pygame.transform.scale2x(pygame.image.load(os.path.join("imgs","bird" + str(x) + ".png"))) for x in range(1,4)]
base_img = pygame.transform.scale2x(pygame.image.load(os.path.join("imgs","base.png")).convert_alpha())

gen = 0

class Weather:
    def __init__(self):
        self.particles = []
        self.weather_type = 'normal'
        
    def update(self, frame_count):
        # Change weather every 30 seconds (900 frames at 30 FPS)
        if frame_count % 900 == 0:
            self.weather_type = random.choice(['normal', 'rain', 'snow'])
            print(f"Weather changed to: {self.weather_type}")  # Debug info
            
        if self.weather_type == 'rain':
            self.add_rain()
        elif self.weather_type == 'snow':
            self.add_snow()
            
    def add_rain(self):
        # Add new raindrops frequently
        if random.randint(1, 3) == 1:  # 33% chance each frame
            self.particles.append({
                'x': random.randint(0, WIN_WIDTH),
                'y': -10,
                'type': 'rain',
                'speed': random.randint(8, 15),
                'length': random.randint(8, 15)
            })
    
    def add_snow(self):
        # Add new snowflakes less frequently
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
        for particle in self.particles[:]:  # Use slice copy to avoid modification during iteration
            if particle['type'] == 'rain':
                # Draw rain as blue lines
                start_pos = (particle['x'], particle['y'])
                end_pos = (particle['x'] + 2, particle['y'] + particle['length'])
                pygame.draw.line(win, (150, 200, 255), start_pos, end_pos, 2)
                
                # Move raindrop down
                particle['y'] += particle['speed']
                
            elif particle['type'] == 'snow':
                # Draw snow as white circles
                pygame.draw.circle(win, (255, 255, 255), 
                                 (int(particle['x']), int(particle['y'])), 
                                 particle['size'])
                
                # Move snowflake down and add horizontal drift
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
    Bird class representing the flappy bird
    """
    MAX_ROTATION = 25
    IMGS = bird_images
    ROT_VEL = 20
    ANIMATION_TIME = 5

    def __init__(self, x, y):
        """
        Initialize the object
        :param x: starting x pos (int)
        :param y: starting y pos (int)
        :return: None
        """
        self.x = x
        self.y = y
        self.tilt = 0  # degrees to tilt
        self.tick_count = 0
        self.vel = 0
        self.height = self.y
        self.img_count = 0
        self.img = self.IMGS[0]

    def jump(self):
        """
        make the bird jump
        :return: None
        """
        self.vel = -10.5
        self.tick_count = 0
        self.height = self.y

    def move(self):
        """
        make the bird move
        :return: None
        """
        self.tick_count += 1

        # for downward acceleration
        displacement = self.vel*(self.tick_count) + 0.5*(3)*(self.tick_count)**2  # calculate displacement

        # terminal velocity
        if displacement >= 16:
            displacement = (displacement/abs(displacement)) * 16

        if displacement < 0:
            displacement -= 2

        self.y = self.y + displacement

        if displacement < 0 or self.y < self.height + 50:  # tilt up
            if self.tilt < self.MAX_ROTATION:
                self.tilt = self.MAX_ROTATION
        else:  # tilt down
            if self.tilt > -90:
                self.tilt -= self.ROT_VEL

    def draw(self, win):
        """
        draw the bird
        :param win: pygame window or surface
        :return: None
        """
        self.img_count += 1

        # For animation of bird, loop through three images
        if self.img_count <= self.ANIMATION_TIME:
            self.img = self.IMGS[0]
        elif self.img_count <= self.ANIMATION_TIME*2:
            self.img = self.IMGS[1]
        elif self.img_count <= self.ANIMATION_TIME*3:
            self.img = self.IMGS[2]
        elif self.img_count <= self.ANIMATION_TIME*4:
            self.img = self.IMGS[1]
        elif self.img_count == self.ANIMATION_TIME*4 + 1:
            self.img = self.IMGS[0]
            self.img_count = 0

        # so when bird is nose diving it isn't flapping
        if self.tilt <= -80:
            self.img = self.IMGS[1]
            self.img_count = self.ANIMATION_TIME*2


        # tilt the bird
        blitRotateCenter(win, self.img, (self.x, self.y), self.tilt)

    def get_mask(self):
        """
        gets the mask for the current image of the bird
        :return: None
        """
        return pygame.mask.from_surface(self.img)


class Pipe():
    """
    represents a pipe object
    """
    BASE_GAP = 200
    GAP = 200
    BASE_VEL = 5  # Base velocity
    VEL = 5       # Current velocity (will be updated based on score)

    def __init__(self, x):
        """
        initialize pipe object
        :param x: int
        :param y: int
        :return" None
        """
        self.x = x
        self.height = 0
        self.base_height = 0  # Store original height for oscillation
        self.oscillation_offset = 0  # Current vertical offset
        self.time_offset = random.uniform(0, 6.28)  # Random phase for each pipe
        self.smooth_offset = 0  # For smoother interpolation

        # where the top and bottom of the pipe is
        self.top = 0
        self.bottom = 0

        self.PIPE_TOP = pygame.transform.flip(pipe_img, False, True)
        self.PIPE_BOTTOM = pipe_img

        self.passed = False

        self.set_height()

    @classmethod
    def update_difficulty(cls, score):
        """
        Update pipe velocity and gap based on current score
        :param score: current game score
        :return: None
        """
        # Update velocity based on score
        if score >= 50:
            cls.VEL = cls.BASE_VEL + 6    # Much faster at score 50+
        elif score >= 40:
            cls.VEL = cls.BASE_VEL + 5    # Faster at score 40+
        elif score >= 30:
            cls.VEL = cls.BASE_VEL + 4    # Faster at score 30+
        elif score >= 20:
            cls.VEL = cls.BASE_VEL + 3    # Faster at score 20+
        elif score >= 15:
            cls.VEL = cls.BASE_VEL + 2    # Faster at score 15+
        elif score >= 10:
            cls.VEL = cls.BASE_VEL + 1    # Slightly faster at score 10+
        elif score >= 5:
            cls.VEL = cls.BASE_VEL + 0.5  # Very slightly faster at score 5+
        else:
            cls.VEL = cls.BASE_VEL         # Base speed

        # Update gap based on score - make it more challenging and variable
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
        """
        set the height of the pipe, from the top of the screen
        :return: None
        """
        self.height = random.randrange(180, 320)  # Adjusted range for smoother oscillation
        self.base_height = self.height  # Store original height
        self.update_positions()

    def update_positions(self):
        """
        Update top and bottom positions based on current height and oscillation
        :return: None
        """
        current_height = self.base_height + self.smooth_offset
        self.height = current_height
        self.top = current_height - self.PIPE_TOP.get_height()
        self.bottom = current_height + self.GAP

    def move(self, frame_count=0):
        """
        move pipe based on vel and handle oscillation
        :param frame_count: current frame for oscillation timing
        :return: None
        """
        # Horizontal movement
        self.x -= self.VEL
        
        # Vertical oscillation if enabled - smoother implementation
        if PIPE_OSCILLATION:
            # Calculate target oscillation offset using sine wave
            target_offset = math.sin(frame_count * OSCILLATION_SPEED + self.time_offset) * OSCILLATION_AMPLITUDE
            
            # Smooth interpolation for less jerky movement
            interpolation_factor = 0.15  # Lower value = smoother but slower response
            self.smooth_offset += (target_offset - self.smooth_offset) * interpolation_factor
            
            self.update_positions()

    def draw(self, win):
        """
        draw both the top and bottom of the pipe
        :param win: pygame window/surface
        :return: None
        """
        # draw top
        win.blit(self.PIPE_TOP, (self.x, self.top))
        # draw bottom
        win.blit(self.PIPE_BOTTOM, (self.x, self.bottom))

    def collide(self, bird, win):
        """
        returns if a point is colliding with the pipe
        :param bird: Bird object
        :return: Bool
        """
        bird_mask = bird.get_mask()
        top_mask = pygame.mask.from_surface(self.PIPE_TOP)
        bottom_mask = pygame.mask.from_surface(self.PIPE_BOTTOM)
        top_offset = (self.x - bird.x, self.top - round(bird.y))
        bottom_offset = (self.x - bird.x, self.bottom - round(bird.y))

        b_point = bird_mask.overlap(bottom_mask, bottom_offset)
        t_point = bird_mask.overlap(top_mask,top_offset)

        if b_point or t_point:
            return True

        return False

class Base:
    """
    Represnts the moving floor of the game
    """
    BASE_VEL = 5
    VEL = 5
    WIDTH = base_img.get_width()
    IMG = base_img

    def __init__(self, y):
        """
        Initialize the object
        :param y: int
        :return: None
        """
        self.y = y
        self.x1 = 0
        self.x2 = self.WIDTH

    @classmethod
    def update_velocity(cls, score):
        """
        Update base velocity to match pipe velocity
        :param score: current game score
        :return: None
        """
        cls.VEL = Pipe.VEL  # Match pipe velocity

    def move(self):
        """
        move floor so it looks like its scrolling
        :return: None
        """
        self.x1 -= self.VEL
        self.x2 -= self.VEL
        if self.x1 + self.WIDTH < 0:
            self.x1 = self.x2 + self.WIDTH

        if self.x2 + self.WIDTH < 0:
            self.x2 = self.x1 + self.WIDTH

    def draw(self, win):
        """
        Draw the floor. This is two images that move together.
        :param win: the pygame surface/window
        :return: None
        """
        win.blit(self.IMG, (self.x1, self.y))
        win.blit(self.IMG, (self.x2, self.y))

def draw_toggle_button(win):
    """
    Draw the oscillation toggle button
    :param win: pygame window surface
    :return: None
    """
    # Button colors
    button_color = (100, 200, 100) if PIPE_OSCILLATION else (200, 100, 100)
    text_color = (255, 255, 255)
    border_color = (50, 50, 50)
    
    # Draw button background
    pygame.draw.rect(win, button_color, (BUTTON_X, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT))
    pygame.draw.rect(win, border_color, (BUTTON_X, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT), 2)
    
    # Draw button text
    font = pygame.font.SysFont("comicsans", 16)
    text = "Osc: ON" if PIPE_OSCILLATION else "Osc: OFF"
    text_surface = font.render(text, True, text_color)
    text_rect = text_surface.get_rect()
    text_x = BUTTON_X + (BUTTON_WIDTH - text_rect.width) // 2
    text_y = BUTTON_Y + (BUTTON_HEIGHT - text_rect.height) // 2
    win.blit(text_surface, (text_x, text_y))

def handle_button_click(mouse_pos):
    """
    Check if button was clicked and toggle oscillation
    :param mouse_pos: tuple of mouse click position (x, y)
    :return: bool indicating if button was clicked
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
    Draw weather control button and current weather status
    :param win: pygame window surface
    :param weather: Weather object
    :return: None
    """
    # Weather status display
    weather_colors = {
        'normal': (100, 100, 100),
        'rain': (100, 150, 255),
        'snow': (200, 200, 255)
    }
    
    button_color = weather_colors.get(weather.weather_type, (100, 100, 100))
    text_color = (255, 255, 255)
    border_color = (50, 50, 50)
    
    # Draw button background
    pygame.draw.rect(win, button_color, 
                    (WEATHER_BUTTON_X, WEATHER_BUTTON_Y, WEATHER_BUTTON_WIDTH, WEATHER_BUTTON_HEIGHT))
    pygame.draw.rect(win, border_color, 
                    (WEATHER_BUTTON_X, WEATHER_BUTTON_Y, WEATHER_BUTTON_WIDTH, WEATHER_BUTTON_HEIGHT), 2)
    
    # Draw weather text
    font = pygame.font.SysFont("comicsans", 14)
    text = weather.weather_type.upper()
    text_surface = font.render(text, True, text_color)
    text_rect = text_surface.get_rect()
    text_x = WEATHER_BUTTON_X + (WEATHER_BUTTON_WIDTH - text_rect.width) // 2
    text_y = WEATHER_BUTTON_Y + (WEATHER_BUTTON_HEIGHT - text_rect.height) // 2
    win.blit(text_surface, (text_x, text_y))

def handle_weather_button_click(mouse_pos, weather):
    """
    Check if weather button was clicked and cycle through weather types
    :param mouse_pos: tuple of mouse click position (x, y)
    :param weather: Weather object
    :return: bool indicating if button was clicked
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
    Rotate a surface and blit it to the window
    :param surf: the surface to blit to
    :param image: the image surface to rotate
    :param topLeft: the top left position of the image
    :param angle: a float value for angle
    :return: None
    """
    rotated_image = pygame.transform.rotate(image, angle)
    new_rect = rotated_image.get_rect(center = image.get_rect(topleft = topleft).center)

    surf.blit(rotated_image, new_rect.topleft)

def draw_window(win, birds, pipes, base, score, gen, pipe_ind, weather):
    """
    draws the windows for the main game loop
    :param win: pygame window surface
    :param bird: a Bird object
    :param pipes: List of pipes
    :param score: score of the game (int)
    :param gen: current generation
    :param pipe_ind: index of closest pipe
    :param weather: Weather object
    :return: None
    """
    if gen == 0:
        gen = 1
    win.blit(bg_img, (0,0))

    # Draw weather effects first (behind everything)
    if WEATHER_EFFECTS:
        weather.draw(win)

    for pipe in pipes:
        pipe.draw(win)

    base.draw(win)
    for bird in birds:
        # draw lines from bird to pipe
        if DRAW_LINES:
            try:
                pygame.draw.line(win, (255,0,0), (bird.x+bird.img.get_width()/2, bird.y + bird.img.get_height()/2), (pipes[pipe_ind].x + pipes[pipe_ind].PIPE_TOP.get_width()/2, pipes[pipe_ind].height), 5)
                pygame.draw.line(win, (255,0,0), (bird.x+bird.img.get_width()/2, bird.y + bird.img.get_height()/2), (pipes[pipe_ind].x + pipes[pipe_ind].PIPE_BOTTOM.get_width()/2, pipes[pipe_ind].bottom), 5)
            except:
                pass
        # draw bird
        bird.draw(win)

    # score
    score_label = STAT_FONT.render("Score: " + str(score),1,(255,255,255))
    win.blit(score_label, (WIN_WIDTH - score_label.get_width() - 15, 10))

    # generations
    score_label = STAT_FONT.render("Gens: " + str(gen-1),1,(255,255,255))
    win.blit(score_label, (10, 10))

    # alive
    score_label = STAT_FONT.render("Alive: " + str(len(birds)),1,(255,255,255))
    win.blit(score_label, (10, 50))

    # speed indicator
    speed_label = STAT_FONT.render("Speed: " + str(round(Pipe.VEL, 1)),1,(255,255,255))
    win.blit(speed_label, (10, 90))

    # gap indicator
    gap_label = STAT_FONT.render("Gap: " + str(Pipe.GAP),1,(255,255,255))
    win.blit(gap_label, (10, 130))

    # Draw toggle button
    draw_toggle_button(win)
    
    # Draw weather button and effects
    if WEATHER_EFFECTS:
        draw_weather_button(win, weather)

    pygame.display.update()


def eval_genomes(genomes, config):
    """
    runs the simulation of the current population of
    birds and sets their fitness based on the distance they
    reach in the game.
    """
    global WIN, gen
    win = WIN
    gen += 1

    # start by creating lists holding the genome itself, the
    # neural network associated with the genome and the
    # bird object that uses that network to play
    nets = []
    birds = []
    ge = []

    for genome_id, genome in genomes:
        genome.fitness = 0  # start with fitness level of 0
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        nets.append(net)
        birds.append(Bird(230,350))
        ge.append(genome)

    base = Base(FLOOR)
    pipes = [Pipe(700)]
    score = 0
    frame_count = 0  # Add frame counter for oscillation
    
    # Initialize weather system
    weather = Weather()

    clock = pygame.time.Clock()

    run = True
    while run and len(birds) > 0:
        clock.tick(30)
        frame_count += 1  # Increment frame counter

        # Update weather
        if WEATHER_EFFECTS:
            weather.update(frame_count)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                pygame.quit()
                quit()
                break
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left mouse button
                    # Check both buttons
                    handle_button_click(event.pos)
                    if WEATHER_EFFECTS:
                        handle_weather_button_click(event.pos, weather)

        pipe_ind = 0
        if len(birds) > 0:
            if len(pipes) > 1 and birds[0].x > pipes[0].x + pipes[0].PIPE_TOP.get_width():
                pipe_ind = 1

        for x, bird in enumerate(birds):
            ge[x].fitness += 0.1
            bird.move()

            # send bird location, top pipe location and bottom pipe location and determine from network whether to jump or not
            output = nets[birds.index(bird)].activate((bird.y, abs(bird.y - pipes[pipe_ind].height), abs(bird.y - pipes[pipe_ind].bottom)))

            if output[0] > 0.5:
                bird.jump()

        base.move()

        rem = []
        add_pipe = False
        for pipe in pipes:
            pipe.move(frame_count)  # Pass frame count for oscillation
            # check for collision
            for bird in birds:
                if pipe.collide(bird, win):
                    ge[birds.index(bird)].fitness -= 1
                    nets.pop(birds.index(bird))
                    ge.pop(birds.index(bird))
                    birds.pop(birds.index(bird))

            if pipe.x + pipe.PIPE_TOP.get_width() < 0:
                rem.append(pipe)

            if not pipe.passed and pipe.x < bird.x:
                pipe.passed = True
                add_pipe = True

        if add_pipe:
            score += 1
            # Update difficulty (speed and gap) based on new score
            Pipe.update_difficulty(score)
            Base.update_velocity(score)
            # can add this line to give more reward for passing through a pipe (not required)
            for genome in ge:
                genome.fitness += 5
            pipes.append(Pipe(WIN_WIDTH))

        for r in rem:
            pipes.remove(r)

        for bird in birds:
            if bird.y + bird.img.get_height() - 10 >= FLOOR or bird.y < -50:
                nets.pop(birds.index(bird))
                ge.pop(birds.index(bird))
                birds.pop(birds.index(bird))

        # Pass weather object to draw function
        draw_window(WIN, birds, pipes, base, score, gen, pipe_ind, weather)

        # break if score gets large enough
        '''if score > 20:
            pickle.dump(nets[0],open("best.pickle", "wb"))
            break'''


def run(config_file):
    """
    runs the NEAT algorithm to train a neural network to play flappy bird.
    :param config_file: location of config file
    :return: None
    """
    config = neat.config.Config(neat.DefaultGenome, neat.DefaultReproduction,
                         neat.DefaultSpeciesSet, neat.DefaultStagnation,
                         config_file)

    # Create the population, which is the top-level object for a NEAT run.
    p = neat.Population(config)

    # Add a stdout reporter to show progress in the terminal.
    p.add_reporter(neat.StdOutReporter(True))
    stats = neat.StatisticsReporter()
    p.add_reporter(stats)
    #p.add_reporter(neat.Checkpointer(5))

    # Run for up to 50 generations.
    winner = p.run(eval_genomes, 50)

    # show final stats
    print('\nBest genome:\n{!s}'.format(winner))


if __name__ == '__main__':
    # Determine path to configuration file. This path manipulation is
    # here so that the script will run successfully regardless of the
    # current working directory.
    local_dir = os.path.dirname(__file__)
    config_path = os.path.join(local_dir, 'config-feedforward.txt')
    run(config_path)