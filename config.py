class Config:
    """Contains all constant game configuration variables."""
    FPS = 30
    SCREENWIDTH = 288
    SCREENHEIGHT = 512
    PIPEGAPSIZE = 100
    BASEY = int(SCREENHEIGHT * 0.79)
    PIPE_VEL_X = -4

    # Resource paths definition
    PLAYERS_LIST = (
        ('assets/sprites/redbox-upflap.png', 'assets/sprites/redbox-midflap.png', 'assets/sprites/redbox-downflap.png'),
        ('assets/sprites/bluebox-upflap.png', 'assets/sprites/bluebox-midflap.png', 'assets/sprites/bluebox-downflap.png'),
        ('assets/sprites/yellowbox-upflap.png', 'assets/sprites/yellowbox-midflap.png', 'assets/sprites/yellowbox-downflap.png'),
    )
    BACKGROUNDS_LIST = (
        'assets/sprites/background-day.png',
        'assets/sprites/background-night.png',
    )
    PIPES_LIST = (
        'assets/sprites/pipe-green.png',
        'assets/sprites/pipe-red.png',
    )
