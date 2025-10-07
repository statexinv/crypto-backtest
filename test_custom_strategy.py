"""
Тестирование стратегии "Дуплет" v2 с LONG и SHORT позициями
"""

from backtest import load_binance_data, run_backtest
from duplet_strategy_v2 import DupletStrategyV2
from visualize import create_duplet_pattern_chart


if __name__ == '__main__':
    # Параметры для август+сентябрь 2025
    SYMBOL = 'BTC/USDT'
    TIMEFRAME = '1d'
    LIMIT = 70  # ~2 месяца дневных свечей (август+сентябрь 2025)
    CASH = 150000  # BTC дороже, нужен больший капитал
    COMMISSION = 0.001  # 0.1%

    print("="*60)
    print("ТЕСТИРОВАНИЕ СТРАТЕГИИ \"ДУПЛЕТ\" V2 (LONG + SHORT)")
    print("="*60)
    print(f"LONG: Рост + Коррекция + Рост + Коррекция")
    print(f"SHORT: Падение + Коррекция + Падение + Коррекция")
    print(f"Инструмент: {SYMBOL}")
    print(f"Таймфрейм: {TIMEFRAME}")
    print(f"Период: август + сентябрь 2025")
    print("="*60)

    # 1. Загружаем данные
    data = load_binance_data(SYMBOL, TIMEFRAME, LIMIT)

    # 2. Запускаем ПОЛНЫЙ бэктест
    results = run_backtest(data, DupletStrategyV2, CASH, COMMISSION)

    # 3. Получаем паттерны из стратегии
    patterns = results._strategy.patterns

    # Считаем LONG и SHORT паттерны
    long_patterns = [p for p in patterns if p.get('type') == 'LONG']
    short_patterns = [p for p in patterns if p.get('type') == 'SHORT']

    print("\n" + "="*60)
    print(f"ПАТТЕРНОВ ОБНАРУЖЕНО:")
    print(f"  LONG: {len(long_patterns)} раз")
    print(f"  SHORT: {len(short_patterns)} раз")
    print(f"  ВСЕГО: {len(patterns)} раз")
    print(f"СДЕЛОК ВЫПОЛНЕНО: {results['# Trades']} раз")
    print("="*60)

    # 4. Детальная визуализация LONG паттернов
    if long_patterns:
        print(f"\n[*] Создание детальной визуализации LONG паттернов...")
        pattern_chart = create_duplet_pattern_chart(data, long_patterns, 'DupletStrategyV2_LONG')
        print(f"[OK] Детальная визуализация LONG: {pattern_chart}")
    else:
        print(f"\n[!] LONG паттернов не обнаружено, визуализация не создана")

    # TODO: Добавить визуализацию для SHORT паттернов
