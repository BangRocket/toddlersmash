"""Paint mode — placeholder for v1."""
import pygame

from .base import BaseMode


class PaintMode(BaseMode):
    def __init__(self, screen, assets):
        super().__init__(screen, assets)
        self.font = pygame.font.Font(None, 96)

    def draw(self) -> None:
        self.screen.fill((30, 20, 40))
        label = self.font.render("Paint mode (coming soon)", True, (255, 255, 255))
        rect = label.get_rect(center=(self.width // 2, self.height // 2))
        self.screen.blit(label, rect)
