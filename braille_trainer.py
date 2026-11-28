"""Тренажёр шрифта Брайля: русский алфавит, цифры и короткие фразы.

Запуск:  py braille_trainer.py
Нужна библиотека pygame:  py -m pip install pygame
"""
import random
import sys

import pygame

# ---------- Данные ----------

ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"

# Буква -> номера закрашенных точек (лево сверху вниз 1-2-3, право 4-5-6)
BRAILLE = {
    "а": "1", "б": "12", "в": "2456", "г": "1245", "д": "145",
    "е": "15", "ё": "16", "ж": "245", "з": "1356", "и": "24",
    "й": "12346", "к": "13", "л": "123", "м": "134", "н": "1345",
    "о": "135", "п": "1234", "р": "1235", "с": "234", "т": "2345",
    "у": "136", "ф": "124", "х": "125", "ц": "14", "ч": "12345",
    "ш": "156", "щ": "1346", "ъ": "12356", "ы": "2346", "ь": "23456",
    "э": "246", "ю": "1256", "я": "1246",
}
NUMBER_SIGN = "3456"
DIGITS = {"1": "1", "2": "12", "3": "14", "4": "145", "5": "15",
          "6": "124", "7": "1245", "8": "125", "9": "24", "0": "245"}

# Задание = (подпись, точки, пояснение)
LETTER_ITEMS = [(ch.upper(), BRAILLE[ch], "") for ch in ALPHABET]
NUMBER_ITEMS = [("#", NUMBER_SIGN, "знак числа")] + [
    (d, DIGITS[d], "цифра") for d in "1234567890"
]
ALL_ITEMS = LETTER_ITEMS + NUMBER_ITEMS

PHRASES = """
мама мыла раму
кот пошел на прогулку
веселый день
синий кит
любовь и голуби
рай и ад
венская вафля
тихий вечер
зеленый чай
белый снег
большой дом
добрый друг
утро в лесу
летний дождь
старый мост
горячий кофе
морской бриз
золотая осень
ночной город
свежий хлеб
читаю книгу
пью воду
солнце встало
птицы поют
река течет
ветер дует
кошка спит
собака лает
дети играют
весна пришла
я люблю музыку
мы идем домой
как твои дела
доброе утро
спокойной ночи
хорошая погода
красный шар
глубокое озеро
высокая гора
быстрая лодка
теплый суп
сладкий мед
горький шоколад
чистое небо
первый снег
ясный день
шумный город
мягкий свет
далекий путь
новый год
пушистый заяц
умный ворон
ворон летит
черный ворон
хлеб да соль
дом милый дом
каждый день
идет дождь
падает снег
пахнет сиренью
шесть точек
шрифт брайля
азбука для пальцев
юный друг
щедрая душа
ежик в тумане
эхо в горах
подъезд дома
съешь яблоко
чашка чая
тише едешь дальше будешь
учиться всегда пора
цветы на окне
жили были дед и баба
оранжевый закат
бумажный змей
лунная дорожка
синяя птица
железная дорога
щи да каша пища наша
яблоки и груши
мир труд май
хорошо сидим
""".strip().splitlines()

STAGE_TITLES = [
    "Этап 1: алфавит и цифры по порядку, с подсказкой",
    "Этап 2: буквы и цифры вразброс, с подсказкой",
    "Этап 3: буквы и цифры по порядку, без подсказки",
    "Этап 4: слова и фразы",
]

# ---------- Экран ----------

W, H = 1100, 780
BG = (30, 30, 40)
WHITE = (240, 240, 240)
GREEN = (80, 200, 120)
RED = (220, 90, 90)
YELLOW = (240, 200, 80)
GREY = (110, 110, 130)
GREY_DARK = (60, 60, 75)

CENTERS = {
    1: (480, 470), 2: (480, 560), 3: (480, 650),
    4: (620, 470), 5: (620, 560), 6: (620, 650),
}
RADIUS = 32
HINT_BTN = (W - 270, 8, 250, 34)  # кнопка подсказки на этапе 4
MSG_ASK = "Выбери точки и нажми Enter"

DOT_KEYS = {
    pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3,
    pygame.K_4: 4, pygame.K_5: 5, pygame.K_6: 6,
    pygame.K_KP1: 1, pygame.K_KP2: 2, pygame.K_KP3: 3,
    pygame.K_KP4: 4, pygame.K_KP5: 5, pygame.K_KP6: 6,
}
STAGE_KEYS = {pygame.K_F1: 0, pygame.K_F2: 1, pygame.K_F3: 2, pygame.K_F4: 3}


def hint_button_at(pos):
    x, y, w, h = HINT_BTN
    return x <= pos[0] < x + w and y <= pos[1] < y + h


def cell_at(pos):
    """Номер ячейки в таблице-подсказке под курсором или None."""
    x, y = pos
    if not (64 <= y < 64 + 4 * 70 and 0 <= x < 11 * 100):
        return None
    i = ((y - 64) // 70) * 11 + x // 100
    return i if i < len(ALL_ITEMS) else None


def dot_at(pos):
    """Номер кружка под курсором или None."""
    for n, (cx, cy) in CENTERS.items():
        if (pos[0] - cx) ** 2 + (pos[1] - cy) ** 2 <= RADIUS ** 2:
            return n
    return None


class Trainer:
    def __init__(self):
        self.pool = []
        self.start_stage(0)

    # ----- состояние -----

    def start_stage(self, stage):
        self.stage = stage
        self.idx = 0
        self.show_hint = False  # этап 4: таблица-подсказка спрятана
        self.reset_answer()
        if stage in (0, 2):
            self.queue = list(ALL_ITEMS)
        elif stage == 1:
            self.queue = list(ALL_ITEMS)
            random.shuffle(self.queue)
        else:
            self.queue = []
            self.next_phrase()

    def reset_answer(self):
        self.selected = set()
        self.hint = set()
        self.waiting = None  # None, "stage" или "phrase"
        self.message = MSG_ASK
        self.color = WHITE

    def next_phrase(self):
        if not self.pool:
            self.pool = list(PHRASES)
            random.shuffle(self.pool)
        self.phrase = self.pool.pop()
        self.pos = 0
        self.skip_spaces()
        self.reset_answer()

    def skip_spaces(self):
        while self.pos < len(self.phrase) and self.phrase[self.pos] == " ":
            self.pos += 1

    def current(self):
        if self.stage == 3:
            ch = self.phrase[self.pos]
            return ch.upper(), BRAILLE[ch], ""
        return self.queue[self.idx]

    def progress(self):
        if self.stage < 3:
            return self.idx, len(self.queue)
        total = sum(1 for c in self.phrase if c != " ")
        done = sum(1 for c in self.phrase[:self.pos] if c != " ")
        return done, total

    # ----- действия -----

    def toggle(self, n):
        if self.waiting:
            return
        if n in self.selected:
            self.selected.remove(n)
        else:
            self.selected.add(n)

    def goto(self, i):
        """Этап 1: перейти к любой букве или цифре."""
        if self.stage != 0:
            return
        self.idx = max(0, min(i, len(self.queue) - 1))
        self.reset_answer()

    def toggle_hint(self):
        if self.stage == 3:
            self.show_hint = not self.show_hint

    def clear(self):
        if not self.waiting:
            self.selected = set()

    def press_enter(self):
        if self.waiting == "stage":
            self.start_stage(self.stage + 1)
            return
        if self.waiting == "phrase":
            self.next_phrase()
            return
        _, dots, _ = self.current()
        correct = {int(d) for d in dots}
        if self.selected == correct:
            self.advance()
        else:
            self.hint = correct
            self.selected = set()
            right = " ".join(str(d) for d in sorted(correct))
            self.message = f"Неверно. Правильно: {right}. Теперь сам"
            self.color = RED

    def advance(self):
        self.selected = set()
        self.hint = set()
        self.message = "Верно!"
        self.color = GREEN
        if self.stage < 3:
            self.idx += 1
            if self.idx >= len(self.queue):
                self.waiting = "stage"
                self.message = f"Этап {self.stage + 1} пройден! Enter - дальше"
                self.color = YELLOW
        else:
            self.pos += 1
            self.skip_spaces()
            if self.pos >= len(self.phrase):
                self.waiting = "phrase"
                self.message = "Фраза готова! Enter - следующая"
                self.color = YELLOW

    # ----- рисование -----

    def draw_reference(self, screen, fonts):
        cols, cw, ch = 11, 100, 70
        for i, (label, dots, _) in enumerate(ALL_ITEMS):
            x = (i % cols) * cw
            y = 64 + (i // cols) * ch
            active = self.stage == 0 and not self.waiting and self.idx == i
            if active:
                pygame.draw.rect(screen, YELLOW, (x + 3, y + 3, cw - 6, ch - 6), 3, border_radius=8)
            else:
                pygame.draw.rect(screen, GREY_DARK, (x + 3, y + 3, cw - 6, ch - 6), 1, border_radius=8)
            lab = fonts["label"].render(label, True, WHITE)
            screen.blit(lab, lab.get_rect(center=(x + 26, y + ch // 2)))
            on = {int(d) for d in dots}
            for n in range(1, 7):
                cx = x + 58 + ((n - 1) // 3) * 18
                cy = y + 16 + ((n - 1) % 3) * 18
                if n in on:
                    pygame.draw.circle(screen, WHITE, (cx, cy), 6)
                else:
                    pygame.draw.circle(screen, GREY, (cx, cy), 6, 1)

    def draw_phrase(self, screen, fonts):
        text = self.phrase.upper()
        adv = min(40, (W - 40) // len(text))
        x0 = (W - len(text) * adv) // 2
        y = 385 if self.show_hint else 190
        for i, c in enumerate(text):
            if c == " ":
                continue
            current = i == self.pos and not self.waiting
            color = GREEN if i < self.pos else (YELLOW if current else GREY)
            surf = fonts["phrase"].render(c, True, color)
            screen.blit(surf, surf.get_rect(center=(x0 + i * adv + adv // 2, y)))
            if current:
                pygame.draw.rect(screen, YELLOW, (x0 + i * adv + 4, y + 30, adv - 8, 4))
        if not self.show_hint:
            note = fonts["small"].render("Пробелы между словами пропускаются", True, GREY)
            screen.blit(note, note.get_rect(center=(W // 2, 260)))

    def draw_hint_button(self, screen, fonts):
        x, y, w, h = HINT_BTN
        pygame.draw.rect(screen, GREY_DARK, HINT_BTN, border_radius=8)
        pygame.draw.rect(screen, YELLOW if self.show_hint else GREY, HINT_BTN, 2, border_radius=8)
        label = "Подсказка (H): скрыть" if self.show_hint else "Подсказка (H): показать"
        t = fonts["small"].render(label, True, WHITE)
        screen.blit(t, t.get_rect(center=(x + w // 2, y + h // 2)))

    def draw(self, screen, fonts):
        screen.fill(BG)
        screen.blit(fonts["mid"].render(STAGE_TITLES[self.stage], True, WHITE), (20, 10))
        done, total = self.progress()
        pygame.draw.rect(screen, GREY_DARK, (20, 48, W - 40, 8), border_radius=4)
        if total:
            pygame.draw.rect(screen, GREEN, (20, 48, int((W - 40) * done / total), 8), border_radius=4)

        if self.stage < 2:
            self.draw_reference(screen, fonts)
            if self.stage == 0:
                tip = fonts["small"].render(
                    "Любую букву или цифру можно выбрать кликом по таблице. Стрелки влево и вправо: назад и вперёд",
                    True, GREY)
                screen.blit(tip, tip.get_rect(center=(W // 2, 372)))
        elif self.stage == 2:
            msg = fonts["mid"].render("Подсказки нет. Вспоминай сам.", True, GREY)
            screen.blit(msg, msg.get_rect(center=(W // 2, 200)))
        else:
            if self.show_hint:
                self.draw_reference(screen, fonts)
            self.draw_phrase(screen, fonts)
            self.draw_hint_button(screen, fonts)

        if not self.waiting:
            label, _, note = self.current()
            big = fonts["big"].render(label, True, WHITE)
            screen.blit(big, big.get_rect(center=(220, 550)))
            if note:
                n = fonts["mid"].render(note, True, GREY)
                screen.blit(n, n.get_rect(center=(220, 640)))
            chosen = " ".join(str(d) for d in sorted(self.selected))
            sel = fonts["mid"].render(f"Выбрано: {chosen}", True, WHITE)
            screen.blit(sel, (780, 535))

        for n, (cx, cy) in CENTERS.items():
            if n in self.selected:
                pygame.draw.circle(screen, WHITE, (cx, cy), RADIUS)
            if n in self.hint:
                pygame.draw.circle(screen, YELLOW, (cx, cy), RADIUS + 7, 4)
            pygame.draw.circle(screen, GREY, (cx, cy), RADIUS, 4)
            num = fonts["small"].render(str(n), True, BG if n in self.selected else GREY)
            screen.blit(num, num.get_rect(center=(cx, cy)))

        msg = fonts["mid"].render(self.message, True, self.color)
        screen.blit(msg, msg.get_rect(center=(W // 2, 715)))
        foot = fonts["small"].render(
            "Точки: мышь или клавиши 1-6   Enter: проверить   Backspace: очистить   F1-F4: этап   Esc: выход",
            True, GREY)
        screen.blit(foot, foot.get_rect(center=(W // 2, 758)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Тренажёр шрифта Брайля")
    names = "arial,segoeui,calibri,dejavusans"
    fonts = {
        "big": pygame.font.SysFont(names, 150, bold=True),
        "phrase": pygame.font.SysFont(names, 38),
        "label": pygame.font.SysFont(names, 26, bold=True),
        "mid": pygame.font.SysFont(names, 28),
        "small": pygame.font.SysFont(names, 20),
    }
    clock = pygame.time.Clock()
    trainer = Trainer()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    trainer.press_enter()
                elif event.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                    trainer.clear()
                elif event.key in (pygame.K_h, pygame.K_TAB):
                    trainer.toggle_hint()
                elif event.key == pygame.K_LEFT:
                    trainer.goto(trainer.idx - 1)
                elif event.key == pygame.K_RIGHT:
                    trainer.goto(trainer.idx + 1)
                elif event.key in DOT_KEYS:
                    trainer.toggle(DOT_KEYS[event.key])
                elif event.key in STAGE_KEYS:
                    trainer.start_stage(STAGE_KEYS[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cell = cell_at(event.pos)
                if trainer.stage == 3 and hint_button_at(event.pos):
                    trainer.toggle_hint()
                elif cell is not None:
                    trainer.goto(cell)
                else:
                    n = dot_at(event.pos)
                    if n is not None:
                        trainer.toggle(n)

        trainer.draw(screen, fonts)
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()