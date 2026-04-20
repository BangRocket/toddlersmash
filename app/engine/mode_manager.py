"""Holds the current mode, handles mode switching and parent menu."""
import pygame


class ModeManager:
    def __init__(self, screen: pygame.Surface, assets):
        self.screen = screen
        self.assets = assets
        self._mode_classes: dict = {}
        self._current = None
        self._current_name = None

    def register(self, name: str, mode_cls) -> None:
        self._mode_classes[name] = mode_cls

    def switch_to(self, name: str) -> None:
        if name not in self._mode_classes:
            return
        self._current = self._mode_classes[name](self.screen, self.assets)
        self._current_name = name

    def handle_events(self, events) -> None:
        if self._current:
            self._current.handle_events(events)

    def update(self, dt: int) -> None:
        if self._current:
            self._current.update(dt)

    def draw(self) -> None:
        if self._current:
            self._current.draw()

    def show_parent_menu(self) -> str:
        """Block and show a simple mode-picker. Returns action string."""
        font = pygame.font.Font(None, 72)
        small = pygame.font.Font(None, 36)
        options = list(self._mode_classes.keys()) + ["quit"]
        selected = 0
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "resume"
                    if event.key in (pygame.K_UP, pygame.K_k):
                        selected = (selected - 1) % len(options)
                    if event.key in (pygame.K_DOWN, pygame.K_j):
                        selected = (selected + 1) % len(options)
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        choice = options[selected]
                        if choice == "quit":
                            return "quit"
                        self.switch_to(choice)
                        return "resume"
            self.screen.fill((30, 30, 40))
            title = font.render("Parent Menu", True, (255, 255, 255))
            self.screen.blit(title, (50, 50))
            hint = small.render("Up/Down to move, Enter to select, Esc to resume", True, (180, 180, 180))
            self.screen.blit(hint, (50, 130))
            for i, opt in enumerate(options):
                color = (255, 220, 80) if i == selected else (200, 200, 200)
                label = font.render(opt, True, color)
                self.screen.blit(label, (80, 200 + i * 80))
            pygame.display.flip()
            clock.tick(30)
