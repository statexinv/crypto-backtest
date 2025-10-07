"""
Кастомная торговая стратегия на основе визуальных паттернов японских свечей

Паттерн входа:
1. Рост от локального лоя: 1-10 зелёных свечей подряд
2. Коррекция: 1 красная свеча
3. Размер коррекции <= 80% от предшествующего роста
"""

from backtesting import Strategy


class CustomPatternStrategy(Strategy):
    """
    Стратегия на основе паттерна: рост + коррекция

    Вход:
    - После 1-10 зелёных свечей подряд
    - Появляется 1 красная свеча коррекции
    - Коррекция не больше 80% от роста

    Выход:
    - Пока не определён (будет добавлен позже)
    """

    # Параметры стратегии
    min_green_candles = 1   # Минимум зелёных свечей
    max_green_candles = 10  # Максимум зелёных свечей
    max_correction_pct = 0.8  # Максимальная коррекция (80%)

    def init(self):
        """Инициализация переменных для отслеживания паттерна"""
        # Счётчик зелёных свечей подряд
        self.green_candles_count = 0

        # Цена начала роста (low первой зелёной свечи)
        self.growth_start_price = None

        # Максимальная цена во время роста (high самой высокой свечи)
        self.growth_max_price = None

        # Для отладки - считаем сколько раз обнаружили паттерн
        self.pattern_detected_count = 0

    def next(self):
        """Логика на каждой свече"""

        # Текущая и предыдущая свечи
        current_close = self.data.Close[-1]
        current_open = self.data.Open[-1]
        current_high = self.data.High[-1]
        current_low = self.data.Low[-1]

        # Определяем цвет свечи
        is_green = current_close > current_open  # Зелёная (бычья)
        is_red = current_close < current_open    # Красная (медвежья)

        # === ОТСЛЕЖИВАНИЕ РОСТА (зелёные свечи) ===
        if is_green:
            # Если это первая зелёная свеча после сброса
            if self.green_candles_count == 0:
                self.growth_start_price = current_low
                self.growth_max_price = current_high
                self.green_candles_count = 1

            # Если продолжается рост
            elif self.green_candles_count < self.max_green_candles:
                self.green_candles_count += 1
                # Обновляем максимум
                if current_high > self.growth_max_price:
                    self.growth_max_price = current_high

            # Если превысили максимум зелёных свечей - сбрасываем
            else:
                self.green_candles_count = 1
                self.growth_start_price = current_low
                self.growth_max_price = current_high

        # === ОБНАРУЖЕНИЕ КОРРЕКЦИИ (красная свеча) ===
        elif is_red:
            # Проверяем, был ли рост перед этим
            if self.green_candles_count >= self.min_green_candles:

                # Рассчитываем размеры роста и коррекции
                growth = self.growth_max_price - self.growth_start_price

                # Коррекция - это откат от максимума до закрытия красной свечи
                correction = self.growth_max_price - current_close

                # Процент коррекции относительно роста
                if growth > 0:
                    correction_ratio = correction / growth

                    # УСЛОВИЕ ВХОДА: коррекция не больше 80% роста
                    if correction_ratio <= self.max_correction_pct:

                        # ПАТТЕРН ОБНАРУЖЕН!
                        self.pattern_detected_count += 1

                        # Логируем обнаружение паттерна
                        print(f"[ПАТТЕРН] Свеча #{len(self.data)}: "
                              f"Рост {self.green_candles_count} свечей, "
                              f"коррекция {correction_ratio*100:.1f}% "
                              f"(макс={self.growth_max_price:.2f}, "
                              f"старт={self.growth_start_price:.2f}, "
                              f"close={current_close:.2f})")

                        # ВХОД В ПОЗИЦИЮ (если не в позиции)
                        if not self.position:
                            self.buy()
                            print(f"[ВХОД] Цена входа: {current_close:.2f}")

            # Сбрасываем счётчик после красной свечи
            self.green_candles_count = 0
            self.growth_start_price = None
            self.growth_max_price = None

        # === ВЫХОД ИЗ ПОЗИЦИИ (временная логика) ===
        # Пока выходим просто через 5 свечей (для тестирования)
        if self.position:
            # Проверяем сколько свечей прошло с момента входа
            bars_in_position = len(self.data) - self.trades[-1].entry_bar if self.trades else 0

            if bars_in_position >= 5:
                self.position.close()
                print(f"[ВЫХОД] Цена выхода: {current_close:.2f} (через 5 свечей)")


class DupletStrategy(Strategy):
    """
    Стратегия "Дуплет" - фигура продолжения бычьего тренда

    Структура паттерна:
    1. Волна роста 1: 1-10 зелёных свечей от локального минимума
    2. Коррекция 1: 1 красная свеча, откат ≤80% от роста волны 1
    3. Волна роста 2: 1-10 зелёных свечей, максимум значительно выше волны 1
    4. Коррекция 2: 1 красная свеча, откат ≤80% от роста волны 2
    5. Вход: открытие следующей свечи после коррекции 2
    """

    # Параметры стратегии
    min_wave_length = 1  # Минимальная длина волны
    max_wave_length = 10  # Максимальная длина волны
    max_correction_pct = 0.8  # Максимальный откат коррекции (80%)
    min_wave2_exceed_pct = 0.02  # Волна 2 должна превысить волну 1 минимум на 2%

    def init(self):
        """Инициализация машины состояний для LONG и SHORT"""

        # === LONG паттерн (восходящий) ===
        self.phase_long = 'IDLE'
        self.wave1_long_start_low = None
        self.wave1_long_max_high = None
        self.wave1_long_length = 0
        self.wave1_long_start_bar = None
        self.wave1_long_end_bar = None
        self.corr1_long_close = None
        self.corr1_long_bar = None
        self.min_allowed_level_long = None
        self.wave2_long_start_low = None
        self.wave2_long_max_high = None
        self.wave2_long_length = 0
        self.wave2_long_start_bar = None
        self.wave2_long_end_bar = None
        self.corr2_long_bar = None

        # === SHORT паттерн (нисходящий) ===
        self.phase_short = 'IDLE'
        self.wave1_short_start_high = None
        self.wave1_short_min_low = None
        self.wave1_short_length = 0
        self.wave1_short_start_bar = None
        self.wave1_short_end_bar = None
        self.corr1_short_close = None
        self.corr1_short_bar = None
        self.max_allowed_level_short = None
        self.wave2_short_start_high = None
        self.wave2_short_min_low = None
        self.wave2_short_length = 0
        self.wave2_short_start_bar = None
        self.wave2_short_end_bar = None
        self.corr2_short_bar = None

        # Счётчики паттернов
        self.pattern_count_long = 0
        self.pattern_count_short = 0

        # История паттернов для визуализации
        self.patterns = []

    def next(self):
        """Логика на каждой свече - обрабатываем LONG и SHORT паттерны"""

        current_close = self.data.Close[-1]
        current_open = self.data.Open[-1]
        current_high = self.data.High[-1]
        current_low = self.data.Low[-1]

        # Определяем цвет свечи
        is_green = current_close > current_open
        is_red = current_close < current_open

        # Обрабатываем LONG паттерн (восходящий)
        self.process_long_pattern(current_close, current_open, current_high, current_low, is_green, is_red)

        # Обрабатываем SHORT паттерн (нисходящий)
        self.process_short_pattern(current_close, current_open, current_high, current_low, is_green, is_red)

        # === ВЫХОД ИЗ ПОЗИЦИИ (временная логика) ===
        if self.position:
            bars_in_position = len(self.data) - self.trades[-1].entry_bar if self.trades else 0

            if bars_in_position >= 5:
                self.position.close()
                print(f"[ВЫХОД] Цена выхода: {current_close:.2f} (через 5 свечей)")

    def process_long_pattern(self, current_close, current_open, current_high, current_low, is_green, is_red):
        """Обработка LONG паттерна (восходящий Дуплет)"""

        # === МАШИНА СОСТОЯНИЙ ДЛЯ LONG ===

        if self.phase == 'IDLE':
            # Ожидание начала волны 1
            if is_green:
                self.phase = 'WAVE1'
                self.wave1_start_low = current_low
                self.wave1_max_high = current_high
                self.wave1_length = 1
                self.wave1_start_bar = len(self.data)

        elif self.phase == 'WAVE1':
            # Отслеживание волны 1
            if is_green:
                self.wave1_length += 1
                if current_high > self.wave1_max_high:
                    self.wave1_max_high = current_high

                # Проверка максимальной длины
                if self.wave1_length > self.max_wave_length:
                    self.reset_pattern()

            elif is_red:
                # Коррекция 1
                if self.wave1_length >= self.min_wave_length:
                    wave1_growth = self.wave1_max_high - self.wave1_start_low
                    correction = self.wave1_max_high - current_close

                    if wave1_growth > 0:
                        correction_ratio = correction / wave1_growth

                        if correction_ratio <= self.max_correction_pct:
                            # Рассчитываем минимально допустимый уровень
                            self.min_allowed_level = self.wave1_max_high - (wave1_growth * self.max_correction_pct)

                            # Проверяем, что коррекция не пробила защитный уровень
                            if current_close < self.min_allowed_level or current_low < self.min_allowed_level:
                                print(f"[ОТМЕНА] Свеча #{len(self.data)}: коррекция 1 пробила защитный уровень {self.min_allowed_level:.2f} (close={current_close:.2f}, low={current_low:.2f})")
                                self.reset_pattern()
                                return

                            # Коррекция 1 валидна
                            self.phase = 'CORR1'
                            self.corr1_close = current_close
                            self.corr1_bar = len(self.data)
                            self.wave1_end_bar = len(self.data) - 1
                            print(f"[Волна 1] Свечи #{self.wave1_start_bar}-#{self.wave1_end_bar}: {self.wave1_length} свечей, low={self.wave1_start_low:.2f}, high={self.wave1_max_high:.2f}")
                            print(f"[Коррекция 1] Свеча #{self.corr1_bar}: откат {correction_ratio*100:.1f}%, защитный уровень={self.min_allowed_level:.2f}")
                        else:
                            self.reset_pattern()
                    else:
                        self.reset_pattern()
                else:
                    self.reset_pattern()

        elif self.phase == 'CORR1':
            # После коррекции 1
            if is_green:
                # КРИТИЧЕСКАЯ ПРОВЕРКА: первая свеча волны 2 не должна пробивать защитный уровень
                if current_low < self.min_allowed_level:
                    print(f"[ОТМЕНА] Свеча #{len(self.data)}: начало волны 2 пробило защитный уровень {self.min_allowed_level:.2f} (low={current_low:.2f})")
                    self.reset_pattern()
                    return

                # Начало волны 2
                self.phase = 'WAVE2'
                self.wave2_start_low = current_low
                self.wave2_max_high = current_high
                self.wave2_length = 1
                self.wave2_start_bar = len(self.data)
            elif is_red:
                # Вторая красная свеча подряд - паттерн отменяется
                print(f"[ОТМЕНА] Свеча #{len(self.data)}: вторая красная свеча подряд")
                self.reset_pattern()

        elif self.phase == 'WAVE2':
            # Отслеживание волны 2
            if is_green:
                # КРИТИЧЕСКАЯ ПРОВЕРКА: свеча не должна пробивать защитный уровень
                if current_low < self.min_allowed_level:
                    print(f"[ОТМЕНА] Свеча #{len(self.data)}: волна 2 пробила защитный уровень {self.min_allowed_level:.2f} (low={current_low:.2f})")
                    self.reset_pattern()
                    return

                self.wave2_length += 1
                if current_high > self.wave2_max_high:
                    self.wave2_max_high = current_high

                # Проверка максимальной длины
                if self.wave2_length > self.max_wave_length:
                    self.reset_pattern()

            elif is_red:
                # Коррекция 2
                if self.wave2_length >= self.min_wave_length:
                    # КРИТИЧЕСКОЕ УСЛОВИЕ: волна 2 должна значительно превысить волну 1
                    required_wave2_high = self.wave1_max_high * (1 + self.min_wave2_exceed_pct)
                    if self.wave2_max_high <= required_wave2_high:
                        # Волна 2 недостаточно превышает волну 1
                        print(f"[ОТМЕНА] Свеча #{len(self.data)}: волна 2 недостаточно превышает волну 1 (требуется >{required_wave2_high:.2f}, получено {self.wave2_max_high:.2f})")
                        self.reset_pattern()
                        return

                    wave2_growth = self.wave2_max_high - self.wave2_start_low
                    correction = self.wave2_max_high - current_close

                    if wave2_growth > 0:
                        correction_ratio = correction / wave2_growth

                        if correction_ratio <= self.max_correction_pct:
                            # ПАТТЕРН "ДУПЛЕТ" ЗАВЕРШЁН!
                            self.pattern_count += 1
                            self.wave2_end_bar = len(self.data) - 1
                            self.corr2_bar = len(self.data)

                            print(f"[Волна 2] Свечи #{self.wave2_start_bar}-#{self.wave2_end_bar}: {self.wave2_length} свечей, low={self.wave2_start_low:.2f}, high={self.wave2_max_high:.2f}")
                            print(f"[Коррекция 2] Свеча #{self.corr2_bar}: откат {correction_ratio*100:.1f}%")
                            print(f"[ДУПЛЕТ #{self.pattern_count}] ПАТТЕРН ЗАВЕРШЕН!")

                            # Сохраняем паттерн для визуализации
                            pattern_info = {
                                'wave1_start_bar': self.wave1_start_bar,
                                'wave1_end_bar': self.wave1_end_bar,
                                'corr1_bar': self.corr1_bar,
                                'wave2_start_bar': self.wave2_start_bar,
                                'wave2_end_bar': self.wave2_end_bar,
                                'corr2_bar': self.corr2_bar,
                                'entry_bar': len(self.data) + 1,  # Вход на следующей свече
                                'wave1_start_low': self.wave1_start_low,
                                'wave1_max_high': self.wave1_max_high,
                                'corr1_close': self.corr1_close,
                                'wave2_start_low': self.wave2_start_low,
                                'wave2_max_high': self.wave2_max_high,
                                'corr2_close': current_close
                            }
                            self.patterns.append(pattern_info)

                            # ВХОД СРАЗУ на следующей свече - устанавливаем флаг
                            self.phase = 'READY'
                        else:
                            print(f"[ОТМЕНА] Свеча #{len(self.data)}: коррекция 2 слишком глубокая ({correction_ratio*100:.1f}%)")
                            self.reset_pattern()
                    else:
                        self.reset_pattern()
                else:
                    self.reset_pattern()

        elif self.phase == 'READY':
            # Вход на следующей свече после коррекции 2
            if not self.position:
                self.buy()
                print(f"[ВХОД ДУПЛЕТ] Свеча #{len(self.data)}, Цена open: {current_open:.2f}, close: {current_close:.2f}")

            # Сброс паттерна после входа
            self.reset_pattern()

        # === ВЫХОД ИЗ ПОЗИЦИИ (временная логика) ===
        if self.position:
            bars_in_position = len(self.data) - self.trades[-1].entry_bar if self.trades else 0

            if bars_in_position >= 5:
                self.position.close()
                print(f"[ВЫХОД] Цена выхода: {current_close:.2f} (через 5 свечей)")

    def reset_pattern(self):
        """Сброс машины состояний"""
        self.phase = 'IDLE'
        self.wave1_start_low = None
        self.wave1_max_high = None
        self.wave1_length = 0
        self.wave1_start_bar = None
        self.wave1_end_bar = None
        self.corr1_close = None
        self.corr1_bar = None
        self.min_allowed_level = None
        self.wave2_start_low = None
        self.wave2_max_high = None
        self.wave2_length = 0
        self.wave2_start_bar = None
        self.wave2_end_bar = None
        self.corr2_bar = None
