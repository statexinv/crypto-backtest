"""
Бэктестинг базовой стратегии для криптовалют
Стратегия: Пересечение скользящих средних (MA Crossover)
"""

import ccxt
import pandas as pd
from backtesting import Backtest, Strategy
from backtesting.lib import crossover
from backtesting.test import SMA
from visualize import export_results, create_enhanced_report, create_trade_chart


def load_binance_data(symbol='BTC/USDT', timeframe='1h', limit=2000):
    """
    Загрузка исторических данных с Binance

    Args:
        symbol: торговая пара (например, 'BTC/USDT')
        timeframe: таймфрейм ('1m', '5m', '15m', '1h', '4h', '1d')
        limit: количество свечей для загрузки

    Returns:
        DataFrame с колонками: Open, High, Low, Close, Volume
    """
    print(f"[*] Загрузка данных {symbol} ({timeframe})...")

    exchange = ccxt.binance()
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

    df = pd.DataFrame(ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)

    print(f"[OK] Загружено {len(df)} свечей")
    print(f"[INFO] Период: {df.index[0]} - {df.index[-1]}")

    return df


class MAcrossStrategy(Strategy):
    """
    Базовая стратегия: пересечение быстрой и медленной скользящих средних

    Вход в лонг: быстрая MA пересекает медленную снизу вверх
    Выход: быстрая MA пересекает медленную сверху вниз
    """

    # Параметры стратегии
    fast_period = 10  # период быстрой MA
    slow_period = 30  # период медленной MA

    def init(self):
        """Инициализация индикаторов"""
        close = self.data.Close
        self.ma_fast = self.I(SMA, close, self.fast_period)
        self.ma_slow = self.I(SMA, close, self.slow_period)

    def next(self):
        """Логика на каждой свече"""

        # Если нет позиции и быстрая MA пересекает медленную снизу вверх - входим в лонг
        if not self.position:
            if crossover(self.ma_fast, self.ma_slow):
                self.buy()

        # Если в позиции и быстрая MA пересекает медленную сверху вниз - закрываем
        elif crossover(self.ma_slow, self.ma_fast):
            self.position.close()


def run_backtest(data, strategy=MAcrossStrategy, cash=10000, commission=0.001):
    """
    Запуск бэктеста

    Args:
        data: DataFrame с данными OHLCV
        strategy: класс стратегии
        cash: начальный капитал
        commission: комиссия (0.001 = 0.1%)

    Returns:
        результаты бэктеста
    """
    print("\n[*] Запуск бэктеста...")

    bt = Backtest(
        data,
        strategy,
        cash=cash,
        commission=commission,
        exclusive_orders=True
    )

    stats = bt.run()
    print("\n" + "="*60)
    print("РЕЗУЛЬТАТЫ БЭКТЕСТА")
    print("="*60)
    print(stats)
    print("="*60)

    # Получаем данные для визуализации
    equity_curve = stats['_equity_curve']['Equity']
    trades_df = stats['_trades']

    # Экспорт результатов в CSV/Excel
    strategy_name = strategy.__name__
    export_results(stats, trades_df, filename=strategy_name)

    # Создаем улучшенный HTML отчет
    html_file = create_enhanced_report(
        stats=stats,
        equity_curve=equity_curve,
        trades_df=trades_df,
        data=data,
        strategy_name=strategy_name
    )

    # Создаем отдельный график со свечами и сделками
    trade_chart_file = create_trade_chart(
        trades_df=trades_df,
        data=data,
        strategy_name=strategy_name
    )

    print(f"\n[OK] Все готово!")
    print(f"    Основной отчет: {html_file}")
    print(f"    График сделок: {trade_chart_file}")

    return stats


if __name__ == '__main__':
    # Параметры
    SYMBOL = 'ETH/USDT'  # Используем ETH - более доступная цена
    TIMEFRAME = '1h'
    LIMIT = 2000
    CASH = 10000
    COMMISSION = 0.001  # 0.1%

    # 1. Загружаем данные
    data = load_binance_data(SYMBOL, TIMEFRAME, LIMIT)

    # 2. Запускаем бэктест
    results = run_backtest(data, MAcrossStrategy, CASH, COMMISSION)
