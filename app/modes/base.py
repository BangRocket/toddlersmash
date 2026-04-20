"""Base class for all modes."""
import pygame


class BaseMode:
    def __init__(self, screen: pygame.Surface, assets):
        self.screen = screen
        self.assets = assets
        self.width, self.height = screen.get_size()

    def handle_events(self, events) -> None:
        pass

    def update(self, dt: int) -> None:
        pass

    def draw(self) -> None:
        pass
