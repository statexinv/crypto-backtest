"""
Стратегия "Дуплет" v2 с поддержкой LONG и SHORT позиций

LONG: Волна роста 1 → Коррекция 1 → Волна роста 2 → Коррекция 2 → Вход в LONG
SHORT: Волна падения 1 → Коррекция 1 → Волна падения 2 → Коррекция 2 → Вход в SHORT
"""

from backtesting import Strategy


class DupletStrategyV2(Strategy):
    """
    Стратегия "Дуплет" v2 - торговля LONG и SHORT позициями
    """

    # Параметры стратегии
    min_wave_length = 1
    max_wave_length = 10
    max_correction_pct = 0.8
    min_wave2_exceed_pct = 0.02

    def init(self):
        """Инициализация для LONG и SHORT"""

        # LONG паттерн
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

        # SHORT паттерн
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

        # Счётчики
        self.pattern_count_long = 0
        self.pattern_count_short = 0
        self.patterns = []

    def next(self):
        """Обработка LONG и SHORT на каждой свече"""

        current_close = self.data.Close[-1]
        current_open = self.data.Open[-1]
        current_high = self.data.High[-1]
        current_low = self.data.Low[-1]

        is_green = current_close > current_open
        is_red = current_close < current_open

        # Обрабатываем оба паттерна параллельно
        self.process_long(current_close, current_open, current_high, current_low, is_green, is_red)
        self.process_short(current_close, current_open, current_high, current_low, is_green, is_red)

        # Выход из позиции
        if self.position:
            bars = len(self.data) - self.trades[-1].entry_bar if self.trades else 0
            if bars >= 5:
                self.position.close()
                print(f"[ВЫХОД] Цена: {current_close:.2f}")

    def process_long(self, close, open_, high, low, is_green, is_red):
        """LONG паттерн (восходящий)"""

        if self.phase_long == 'IDLE':
            if is_green:
                self.phase_long = 'WAVE1'
                self.wave1_long_start_low = low
                self.wave1_long_max_high = high
                self.wave1_long_length = 1
                self.wave1_long_start_bar = len(self.data)

        elif self.phase_long == 'WAVE1':
            if is_green:
                self.wave1_long_length += 1
                if high > self.wave1_long_max_high:
                    self.wave1_long_max_high = high
                if self.wave1_long_length > self.max_wave_length:
                    self.reset_long()
            elif is_red:
                if self.wave1_long_length >= self.min_wave_length:
                    growth = self.wave1_long_max_high - self.wave1_long_start_low
                    correction = self.wave1_long_max_high - close
                    if growth > 0:
                        corr_ratio = correction / growth
                        if corr_ratio <= self.max_correction_pct:
                            self.min_allowed_level_long = self.wave1_long_max_high - (growth * self.max_correction_pct)
                            if close < self.min_allowed_level_long or low < self.min_allowed_level_long:
                                print(f"[LONG ОТМЕНА] #{len(self.data)}: коррекция 1 пробила уровень {self.min_allowed_level_long:.2f}")
                                self.reset_long()
                                return
                            self.phase_long = 'CORR1'
                            self.corr1_long_close = close
                            self.corr1_long_bar = len(self.data)
                            self.wave1_long_end_bar = len(self.data) - 1
                            print(f"[LONG Волна 1] #{self.wave1_long_start_bar}-#{self.wave1_long_end_bar}: {self.wave1_long_length} свечей")
                            print(f"[LONG Коррекция 1] #{self.corr1_long_bar}: {corr_ratio*100:.1f}%, защита={self.min_allowed_level_long:.2f}")
                        else:
                            self.reset_long()
                    else:
                        self.reset_long()
                else:
                    self.reset_long()

        elif self.phase_long == 'CORR1':
            if is_green:
                if low < self.min_allowed_level_long:
                    print(f"[LONG ОТМЕНА] #{len(self.data)}: волна 2 старт пробил уровень")
                    self.reset_long()
                    return
                self.phase_long = 'WAVE2'
                self.wave2_long_start_low = low
                self.wave2_long_max_high = high
                self.wave2_long_length = 1
                self.wave2_long_start_bar = len(self.data)
            elif is_red:
                print(f"[LONG ОТМЕНА] #{len(self.data)}: 2 красные подряд")
                self.reset_long()

        elif self.phase_long == 'WAVE2':
            if is_green:
                if low < self.min_allowed_level_long:
                    print(f"[LONG ОТМЕНА] #{len(self.data)}: волна 2 пробила уровень")
                    self.reset_long()
                    return
                self.wave2_long_length += 1
                if high > self.wave2_long_max_high:
                    self.wave2_long_max_high = high
                if self.wave2_long_length > self.max_wave_length:
                    self.reset_long()
            elif is_red:
                if self.wave2_long_length >= self.min_wave_length:
                    required = self.wave1_long_max_high * (1 + self.min_wave2_exceed_pct)
                    if self.wave2_long_max_high <= required:
                        print(f"[LONG ОТМЕНА] #{len(self.data)}: волна 2 недостаточно превышает волну 1")
                        self.reset_long()
                        return
                    growth = self.wave2_long_max_high - self.wave2_long_start_low
                    correction = self.wave2_long_max_high - close
                    if growth > 0:
                        corr_ratio = correction / growth
                        if corr_ratio <= self.max_correction_pct:
                            self.pattern_count_long += 1
                            self.wave2_long_end_bar = len(self.data) - 1
                            self.corr2_long_bar = len(self.data)
                            print(f"[LONG Волна 2] #{self.wave2_long_start_bar}-#{self.wave2_long_end_bar}: {self.wave2_long_length} свечей")
                            print(f"[LONG Коррекция 2] #{self.corr2_long_bar}: {corr_ratio*100:.1f}%")
                            print(f"[LONG ДУПЛЕТ #{self.pattern_count_long}] ЗАВЕРШЕН!")

                            pattern_info = {
                                'type': 'LONG',
                                'wave1_start_bar': self.wave1_long_start_bar,
                                'wave1_end_bar': self.wave1_long_end_bar,
                                'corr1_bar': self.corr1_long_bar,
                                'wave2_start_bar': self.wave2_long_start_bar,
                                'wave2_end_bar': self.wave2_long_end_bar,
                                'corr2_bar': self.corr2_long_bar,
                                'entry_bar': len(self.data) + 1,
                                'wave1_start_low': self.wave1_long_start_low,
                                'wave1_max_high': self.wave1_long_max_high,
                                'corr1_close': self.corr1_long_close,
                                'wave2_start_low': self.wave2_long_start_low,
                                'wave2_max_high': self.wave2_long_max_high,
                                'corr2_close': close
                            }
                            self.patterns.append(pattern_info)
                            # Вход сразу после обнаружения паттерна (исполнится на следующем баре)
                            if not self.position:
                                self.buy()
                                print(f"[LONG ВХОД] #{len(self.data)}, цена: {close:.2f}")
                            self.reset_long()
                        else:
                            print(f"[LONG ОТМЕНА] #{len(self.data)}: коррекция 2 слишком глубокая")
                            self.reset_long()
                    else:
                        self.reset_long()
                else:
                    self.reset_long()

    def process_short(self, close, open_, high, low, is_green, is_red):
        """SHORT паттерн (нисходящий - зеркало LONG)"""

        if self.phase_short == 'IDLE':
            if is_red:
                self.phase_short = 'WAVE1'
                self.wave1_short_start_high = high
                self.wave1_short_min_low = low
                self.wave1_short_length = 1
                self.wave1_short_start_bar = len(self.data)

        elif self.phase_short == 'WAVE1':
            if is_red:
                self.wave1_short_length += 1
                if low < self.wave1_short_min_low:
                    self.wave1_short_min_low = low
                if self.wave1_short_length > self.max_wave_length:
                    self.reset_short()
            elif is_green:
                if self.wave1_short_length >= self.min_wave_length:
                    fall = self.wave1_short_start_high - self.wave1_short_min_low
                    correction = close - self.wave1_short_min_low
                    if fall > 0:
                        corr_ratio = correction / fall
                        if corr_ratio <= self.max_correction_pct:
                            self.max_allowed_level_short = self.wave1_short_min_low + (fall * self.max_correction_pct)
                            if close > self.max_allowed_level_short or high > self.max_allowed_level_short:
                                print(f"[SHORT ОТМЕНА] #{len(self.data)}: коррекция 1 пробила уровень {self.max_allowed_level_short:.2f}")
                                self.reset_short()
                                return
                            self.phase_short = 'CORR1'
                            self.corr1_short_close = close
                            self.corr1_short_bar = len(self.data)
                            self.wave1_short_end_bar = len(self.data) - 1
                            print(f"[SHORT Волна 1] #{self.wave1_short_start_bar}-#{self.wave1_short_end_bar}: {self.wave1_short_length} свечей")
                            print(f"[SHORT Коррекция 1] #{self.corr1_short_bar}: {corr_ratio*100:.1f}%, защита={self.max_allowed_level_short:.2f}")
                        else:
                            self.reset_short()
                    else:
                        self.reset_short()
                else:
                    self.reset_short()

        elif self.phase_short == 'CORR1':
            if is_red:
                if high > self.max_allowed_level_short:
                    print(f"[SHORT ОТМЕНА] #{len(self.data)}: волна 2 старт пробил уровень")
                    self.reset_short()
                    return
                self.phase_short = 'WAVE2'
                self.wave2_short_start_high = high
                self.wave2_short_min_low = low
                self.wave2_short_length = 1
                self.wave2_short_start_bar = len(self.data)
            elif is_green:
                print(f"[SHORT ОТМЕНА] #{len(self.data)}: 2 зеленые подряд")
                self.reset_short()

        elif self.phase_short == 'WAVE2':
            if is_red:
                if high > self.max_allowed_level_short:
                    print(f"[SHORT ОТМЕНА] #{len(self.data)}: волна 2 пробила уровень")
                    self.reset_short()
                    return
                self.wave2_short_length += 1
                if low < self.wave2_short_min_low:
                    self.wave2_short_min_low = low
                if self.wave2_short_length > self.max_wave_length:
                    self.reset_short()
            elif is_green:
                if self.wave2_short_length >= self.min_wave_length:
                    required = self.wave1_short_min_low * (1 - self.min_wave2_exceed_pct)
                    if self.wave2_short_min_low >= required:
                        print(f"[SHORT ОТМЕНА] #{len(self.data)}: волна 2 недостаточно ниже волны 1")
                        self.reset_short()
                        return
                    fall = self.wave2_short_start_high - self.wave2_short_min_low
                    correction = close - self.wave2_short_min_low
                    if fall > 0:
                        corr_ratio = correction / fall
                        if corr_ratio <= self.max_correction_pct:
                            self.pattern_count_short += 1
                            self.wave2_short_end_bar = len(self.data) - 1
                            self.corr2_short_bar = len(self.data)
                            print(f"[SHORT Волна 2] #{self.wave2_short_start_bar}-#{self.wave2_short_end_bar}: {self.wave2_short_length} свечей")
                            print(f"[SHORT Коррекция 2] #{self.corr2_short_bar}: {corr_ratio*100:.1f}%")
                            print(f"[SHORT ДУПЛЕТ #{self.pattern_count_short}] ЗАВЕРШЕН!")

                            pattern_info = {
                                'type': 'SHORT',
                                'wave1_start_bar': self.wave1_short_start_bar,
                                'wave1_end_bar': self.wave1_short_end_bar,
                                'corr1_bar': self.corr1_short_bar,
                                'wave2_start_bar': self.wave2_short_start_bar,
                                'wave2_end_bar': self.wave2_short_end_bar,
                                'corr2_bar': self.corr2_short_bar,
                                'entry_bar': len(self.data) + 1,
                                'wave1_start_high': self.wave1_short_start_high,
                                'wave1_min_low': self.wave1_short_min_low,
                                'corr1_close': self.corr1_short_close,
                                'wave2_start_high': self.wave2_short_start_high,
                                'wave2_min_low': self.wave2_short_min_low,
                                'corr2_close': close
                            }
                            self.patterns.append(pattern_info)
                            # Вход сразу после обнаружения паттерна (исполнится на следующем баре)
                            if not self.position:
                                self.sell()
                                print(f"[SHORT ВХОД] #{len(self.data)}, цена: {close:.2f}")
                            self.reset_short()
                        else:
                            print(f"[SHORT ОТМЕНА] #{len(self.data)}: коррекция 2 слишком глубокая")
                            self.reset_short()
                    else:
                        self.reset_short()
                else:
                    self.reset_short()

    def reset_long(self):
        """Сброс LONG паттерна"""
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

    def reset_short(self):
        """Сброс SHORT паттерна"""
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
