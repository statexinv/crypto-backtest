"""
Модуль для визуализации результатов бэктестинга
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime


def calculate_long_short_stats(trades_df):
    """
    Рассчитывает отдельную статистику для лонг и шорт позиций

    Args:
        trades_df: DataFrame со сделками

    Returns:
        dict с метриками для лонг и шорт позиций
    """
    if trades_df.empty or 'Size' not in trades_df.columns:
        return None

    # Разделяем на лонг и шорт
    long_trades = trades_df[trades_df['Size'] > 0]
    short_trades = trades_df[trades_df['Size'] < 0]

    def calc_metrics(df):
        if df.empty:
            return {
                'count': 0,
                'win_rate': 0,
                'avg_return': 0,
                'total_return': 0,
                'best': 0,
                'worst': 0
            }

        returns = df['ReturnPct'] if 'ReturnPct' in df.columns else df['PnL'] / df['EntryPrice'] * 100
        wins = returns > 0

        return {
            'count': len(df),
            'win_rate': wins.sum() / len(df) * 100 if len(df) > 0 else 0,
            'avg_return': returns.mean(),
            'total_return': returns.sum(),
            'best': returns.max(),
            'worst': returns.min()
        }

    return {
        'long': calc_metrics(long_trades),
        'short': calc_metrics(short_trades)
    }


def export_results(stats, trades_df, filename='backtest_results'):
    """
    Экспорт результатов в CSV и Excel

    Args:
        stats: статистика бэктеста
        trades_df: DataFrame со сделками
        filename: базовое имя файла
    """
    print(f"\n[*] Экспорт результатов...")

    # Экспорт статистики в CSV
    stats_df = pd.DataFrame([stats])
    stats_file = f"{filename}_stats.csv"
    stats_df.to_csv(stats_file, index=False, encoding='utf-8-sig')
    print(f"[OK] Статистика сохранена: {stats_file}")

    # Экспорт сделок в CSV и Excel
    if not trades_df.empty:
        trades_csv = f"{filename}_trades.csv"
        trades_xlsx = f"{filename}_trades.xlsx"

        trades_df.to_csv(trades_csv, index=False, encoding='utf-8-sig')
        trades_df.to_excel(trades_xlsx, index=False)

        print(f"[OK] Сделки сохранены: {trades_csv}")
        print(f"[OK] Сделки сохранены: {trades_xlsx}")
    else:
        print("[!] Нет сделок для экспорта")


def create_enhanced_report(stats, equity_curve, trades_df, data, strategy_name='Strategy'):
    """
    Создание улучшенного HTML отчета с несколькими графиками

    Args:
        stats: статистика бэктеста
        equity_curve: Series с эквити кривой
        trades_df: DataFrame со сделками
        data: исходные данные OHLCV
        strategy_name: название стратегии
    """
    print(f"\n[*] Создание HTML отчета...")

    # Создаем фигуру с подграфиками
    fig = make_subplots(
        rows=4, cols=1,
        subplot_titles=(
            'Equity Curve (Кривая капитала)',
            'Распределение прибыли/убытка по сделкам',
            'Цена и сделки',
            'Drawdown (Просадка)'
        ),
        specs=[
            [{"type": "scatter"}],
            [{"type": "bar"}],
            [{}],
            [{"type": "scatter"}]
        ],
        row_heights=[0.20, 0.15, 0.45, 0.20],
        vertical_spacing=0.08
    )

    # 1. Equity Curve
    fig.add_trace(
        go.Scatter(
            x=equity_curve.index,
            y=equity_curve.values,
            mode='lines',
            name='Equity',
            line=dict(color='#2E86C1', width=2),
            fill='tozeroy',
            fillcolor='rgba(46, 134, 193, 0.1)'
        ),
        row=1, col=1
    )

    # 2. Распределение P&L по сделкам
    if not trades_df.empty and 'ReturnPct' in trades_df.columns:
        returns = trades_df['ReturnPct'].values
        colors = ['green' if x > 0 else 'red' for x in returns]

        fig.add_trace(
            go.Bar(
                x=list(range(1, len(returns) + 1)),
                y=returns,
                marker_color=colors,
                name='P&L %',
                showlegend=False
            ),
            row=2, col=1
        )

    # 3. Цена и сделки
    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data['Close'],
            mode='lines',
            name='Цена',
            line=dict(color='#34495E', width=1)
        ),
        row=3, col=1
    )

    # Добавляем маркеры сделок с различением LONG и SHORT
    if not trades_df.empty and 'Size' in trades_df.columns:
        # Разделяем сделки на LONG и SHORT
        long_trades = trades_df[trades_df['Size'] > 0]
        short_trades = trades_df[trades_df['Size'] < 0]

        # BUY (вход в LONG)
        if len(long_trades) > 0 and 'EntryTime' in long_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(long_trades['EntryTime']),
                    y=long_trades['EntryPrice'],
                    mode='markers',
                    name='BUY (вход LONG)',
                    marker=dict(symbol='triangle-up', size=15, color='green', line=dict(width=2, color='darkgreen')),
                    showlegend=True
                ),
                row=3, col=1
            )

        # SHORT (вход в SHORT)
        if len(short_trades) > 0 and 'EntryTime' in short_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(short_trades['EntryTime']),
                    y=short_trades['EntryPrice'],
                    mode='markers',
                    name='SHORT (вход SHORT)',
                    marker=dict(symbol='triangle-down', size=15, color='orange', line=dict(width=2, color='darkorange')),
                    showlegend=True
                ),
                row=3, col=1
            )

        # SELL (выход из LONG)
        if len(long_trades) > 0 and 'ExitTime' in long_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(long_trades['ExitTime']),
                    y=long_trades['ExitPrice'],
                    mode='markers',
                    name='SELL (выход LONG)',
                    marker=dict(symbol='triangle-down', size=15, color='red', line=dict(width=2, color='darkred')),
                    showlegend=True
                ),
                row=3, col=1
            )

        # COVER (выход из SHORT)
        if len(short_trades) > 0 and 'ExitTime' in short_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(short_trades['ExitTime']),
                    y=short_trades['ExitPrice'],
                    mode='markers',
                    name='COVER (выход SHORT)',
                    marker=dict(symbol='triangle-up', size=15, color='blue', line=dict(width=2, color='darkblue')),
                    showlegend=True
                ),
                row=3, col=1
            )

    # 4. Drawdown (добавляем ДО маркеров)
    running_max = equity_curve.cummax()
    drawdown = (equity_curve - running_max) / running_max * 100

    fig.add_trace(
        go.Scatter(
            x=drawdown.index,
            y=drawdown.values,
            mode='lines',
            name='Drawdown %',
            line=dict(color='#E74C3C', width=2),
            fill='tozeroy',
            fillcolor='rgba(231, 76, 60, 0.2)'
        ),
        row=4, col=1
    )

    # Рассчитываем статистику лонг/шорт
    long_short_stats = calculate_long_short_stats(trades_df)

    # Добавляем статистику в аннотации
    annotations = []

    # Основная статистика
    stats_text = f"""
    <b>Ключевые метрики:</b><br>
    Return: {stats['Return [%]']:.2f}%<br>
    <br>
    <b>Коэффициенты риска:</b><br>
    Sharpe Ratio: {stats['Sharpe Ratio']:.2f}<br>
    Sortino Ratio: {stats['Sortino Ratio']:.2f}<br>
    Calmar Ratio: {stats['Calmar Ratio']:.2f}<br>
    <br>
    Max Drawdown: {stats['Max. Drawdown [%]']:.2f}%<br>
    Win Rate: {stats['Win Rate [%]']:.2f}%<br>
    Trades: {stats['# Trades']}<br>
    """

    # Добавляем Long/Short статистику если есть
    if long_short_stats:
        long_stats = long_short_stats['long']
        short_stats = long_short_stats['short']

        long_short_text = f"""
        <b>Long позиции:</b><br>
        Trades: {long_stats['count']}<br>
        Win Rate: {long_stats['win_rate']:.1f}%<br>
        Avg Return: {long_stats['avg_return']:.2f}%<br>
        Total Return: {long_stats['total_return']:.2f}%<br>
        <br>
        <b>Short позиции:</b><br>
        Trades: {short_stats['count']}<br>
        Win Rate: {short_stats['win_rate']:.1f}%<br>
        Avg Return: {short_stats['avg_return']:.2f}%<br>
        Total Return: {short_stats['total_return']:.2f}%<br>
        """

        # Добавляем вторую аннотацию для long/short
        annotations.append(
            dict(
                text=long_short_text,
                xref="paper", yref="paper",
                x=0.98, y=0.98,
                showarrow=False,
                bgcolor="rgba(255, 255, 255, 0.8)",
                bordercolor="black",
                borderwidth=1,
                font=dict(size=11),
                align="left",
                xanchor="right",
                yanchor="top"
            )
        )

    annotations.append(
        dict(
            text=stats_text,
            xref="paper", yref="paper",
            x=0.02, y=0.98,
            showarrow=False,
            bgcolor="rgba(255, 255, 255, 0.8)",
            bordercolor="black",
            borderwidth=1,
            font=dict(size=11),
            align="left",
            xanchor="left",
            yanchor="top"
        )
    )

    # Обновляем layout
    fig.update_layout(
        title=dict(
            text=f'<b>{strategy_name} - Отчет о бэктестинге</b><br><sub>Период: {data.index[0].strftime("%Y-%m-%d")} - {data.index[-1].strftime("%Y-%m-%d")}</sub>',
            x=0.5,
            xanchor='center',
            font=dict(size=20)
        ),
        height=1200,
        showlegend=True,
        template='plotly_white',
        hovermode='x unified',
        annotations=annotations  # Добавляем все аннотации (маркеры сделок + статистика)
    )

    # Обновляем оси и отключаем matches для независимых графиков
    fig.update_xaxes(title_text="Дата", row=1, col=1, matches=None)
    fig.update_yaxes(title_text="Капитал ($)", row=1, col=1, matches=None)

    fig.update_xaxes(title_text="Номер сделки", row=2, col=1, matches=None)
    fig.update_yaxes(title_text="Прибыль/Убыток (%)", row=2, col=1, matches=None)

    fig.update_xaxes(title_text="Дата", row=3, col=1, matches=None)
    fig.update_yaxes(title_text="Цена ($)", row=3, col=1, matches=None)

    fig.update_xaxes(title_text="Дата", row=4, col=1, matches=None)
    fig.update_yaxes(title_text="Drawdown (%)", row=4, col=1, matches=None)

    # Сохраняем HTML
    html_file = f"{strategy_name}_report.html"
    fig.write_html(html_file)
    print(f"[OK] HTML отчет сохранен: {html_file}")

    return html_file


def create_trade_chart(trades_df, data, strategy_name='Strategy'):
    """
    Создание отдельного графика со свечами и сделками для детального анализа

    Args:
        trades_df: DataFrame со сделками
        data: исходные данные OHLCV
        strategy_name: название стратегии

    Returns:
        имя созданного HTML файла
    """
    print(f"\n[*] Создание графика сделок на свечах...")

    # Создаем фигуру
    fig = go.Figure()

    # Добавляем японские свечи
    fig.add_trace(
        go.Candlestick(
            x=data.index,
            open=data['Open'],
            high=data['High'],
            low=data['Low'],
            close=data['Close'],
            name='Цена',
            increasing_line_color='#26A69A',
            decreasing_line_color='#EF5350'
        )
    )

    # Добавляем маркеры сделок с различением LONG и SHORT
    if not trades_df.empty and 'Size' in trades_df.columns:
        # Разделяем сделки на LONG и SHORT
        long_trades = trades_df[trades_df['Size'] > 0]
        short_trades = trades_df[trades_df['Size'] < 0]

        # BUY (вход в LONG)
        if len(long_trades) > 0 and 'EntryTime' in long_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(long_trades['EntryTime']),
                    y=long_trades['EntryPrice'],
                    mode='markers',
                    name='BUY (вход LONG)',
                    marker=dict(
                        symbol='triangle-up',
                        size=18,
                        color='green',
                        line=dict(width=2, color='darkgreen')
                    ),
                    hovertemplate='<b>BUY (вход LONG)</b><br>Цена: %{y:.2f}<br>Время: %{x}<extra></extra>'
                )
            )

        # SHORT (вход в SHORT)
        if len(short_trades) > 0 and 'EntryTime' in short_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(short_trades['EntryTime']),
                    y=short_trades['EntryPrice'],
                    mode='markers',
                    name='SHORT (вход SHORT)',
                    marker=dict(
                        symbol='triangle-down',
                        size=18,
                        color='orange',
                        line=dict(width=2, color='darkorange')
                    ),
                    hovertemplate='<b>SHORT (вход SHORT)</b><br>Цена: %{y:.2f}<br>Время: %{x}<extra></extra>'
                )
            )

        # SELL (выход из LONG)
        if len(long_trades) > 0 and 'ExitTime' in long_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(long_trades['ExitTime']),
                    y=long_trades['ExitPrice'],
                    mode='markers',
                    name='SELL (выход LONG)',
                    marker=dict(
                        symbol='triangle-down',
                        size=18,
                        color='red',
                        line=dict(width=2, color='darkred')
                    ),
                    hovertemplate='<b>SELL (выход LONG)</b><br>Цена: %{y:.2f}<br>Время: %{x}<extra></extra>'
                )
            )

        # COVER (выход из SHORT)
        if len(short_trades) > 0 and 'ExitTime' in short_trades.columns:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(short_trades['ExitTime']),
                    y=short_trades['ExitPrice'],
                    mode='markers',
                    name='COVER (выход SHORT)',
                    marker=dict(
                        symbol='triangle-up',
                        size=18,
                        color='blue',
                        line=dict(width=2, color='darkblue')
                    ),
                    hovertemplate='<b>COVER (выход SHORT)</b><br>Цена: %{y:.2f}<br>Время: %{x}<extra></extra>'
                )
            )

    # Настраиваем layout
    fig.update_layout(
        title=dict(
            text=f'<b>{strategy_name} - Анализ сделок на японских свечах</b><br><sub>Период: {data.index[0].strftime("%Y-%m-%d")} - {data.index[-1].strftime("%Y-%m-%d")}</sub>',
            x=0.5,
            xanchor='center',
            font=dict(size=18)
        ),
        xaxis_title='Дата',
        yaxis_title='Цена ($)',
        height=800,
        template='plotly_white',
        hovermode='x unified',
        xaxis_rangeslider_visible=False,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01,
            bgcolor="rgba(255, 255, 255, 0.8)",
            bordercolor="black",
            borderwidth=1
        )
    )

    # Сохраняем HTML
    html_file = f"{strategy_name}_trades_chart.html"
    fig.write_html(html_file)
    print(f"[OK] График сделок сохранен: {html_file}")

    return html_file


def create_duplet_pattern_chart(data, patterns, strategy_name='DupletStrategy'):
    """
    Создание детального графика с визуализацией всех фаз паттерна "Дуплет"

    Args:
        data: исходные данные OHLCV
        patterns: список паттернов со всеми фазами
        strategy_name: название стратегии

    Returns:
        имя созданного HTML файла
    """
    print(f"\n[*] Создание детального графика паттернов Дуплет...")

    # Создаем фигуру
    fig = go.Figure()

    # Добавляем японские свечи
    fig.add_trace(
        go.Candlestick(
            x=data.index,
            open=data['Open'],
            high=data['High'],
            low=data['Low'],
            close=data['Close'],
            name='Цена',
            increasing_line_color='#26A69A',
            decreasing_line_color='#EF5350'
        )
    )

    # Добавляем маркеры для каждого паттерна
    for i, pattern in enumerate(patterns, 1):
        pattern_num = i

        # Получаем timestamp для каждой фазы
        wave1_start_time = data.index[pattern['wave1_start_bar'] - 1]
        wave1_end_time = data.index[pattern['wave1_end_bar'] - 1]
        corr1_time = data.index[pattern['corr1_bar'] - 1]
        wave2_start_time = data.index[pattern['wave2_start_bar'] - 1]
        wave2_end_time = data.index[pattern['wave2_end_bar'] - 1]
        corr2_time = data.index[pattern['corr2_bar'] - 1]
        entry_time = data.index[pattern['entry_bar'] - 1] if pattern['entry_bar'] <= len(data) else data.index[-1]

        # Маркер 1: Начало волны 1
        fig.add_trace(
            go.Scatter(
                x=[wave1_start_time],
                y=[pattern['wave1_start_low']],
                mode='markers+text',
                name=f'Паттерн #{pattern_num}',
                marker=dict(symbol='circle', size=15, color='blue', line=dict(width=2, color='darkblue')),
                text=['1'],
                textposition='top center',
                textfont=dict(size=14, color='white', family='Arial Black'),
                hovertemplate=f'<b>Паттерн #{pattern_num}: Волна 1 старт</b><br>Цена: %{{y:.2f}}<br>Время: %{{x}}<extra></extra>',
                showlegend=(i == 1)
            )
        )

        # Маркер 2: Коррекция 1
        fig.add_trace(
            go.Scatter(
                x=[corr1_time],
                y=[pattern['corr1_close']],
                mode='markers+text',
                name=f'Паттерн #{pattern_num}',
                marker=dict(symbol='circle', size=15, color='orange', line=dict(width=2, color='darkorange')),
                text=['2'],
                textposition='top center',
                textfont=dict(size=14, color='white', family='Arial Black'),
                hovertemplate=f'<b>Паттерн #{pattern_num}: Коррекция 1</b><br>Цена: %{{y:.2f}}<br>Время: %{{x}}<extra></extra>',
                showlegend=False
            )
        )

        # Маркер 3: Начало волны 2
        fig.add_trace(
            go.Scatter(
                x=[wave2_start_time],
                y=[pattern['wave2_start_low']],
                mode='markers+text',
                name=f'Паттерн #{pattern_num}',
                marker=dict(symbol='circle', size=15, color='purple', line=dict(width=2, color='indigo')),
                text=['3'],
                textposition='top center',
                textfont=dict(size=14, color='white', family='Arial Black'),
                hovertemplate=f'<b>Паттерн #{pattern_num}: Волна 2 старт</b><br>Цена: %{{y:.2f}}<br>Время: %{{x}}<extra></extra>',
                showlegend=False
            )
        )

        # Маркер 4: Конец волны 2 (максимум)
        fig.add_trace(
            go.Scatter(
                x=[wave2_end_time],
                y=[pattern['wave2_max_high']],
                mode='markers+text',
                name=f'Паттерн #{pattern_num}',
                marker=dict(symbol='circle', size=15, color='green', line=dict(width=2, color='darkgreen')),
                text=['4'],
                textposition='top center',
                textfont=dict(size=14, color='white', family='Arial Black'),
                hovertemplate=f'<b>Паттерн #{pattern_num}: Волна 2 пик</b><br>Цена: %{{y:.2f}}<br>Время: %{{x}}<extra></extra>',
                showlegend=False
            )
        )

        # Маркер 5: Коррекция 2
        fig.add_trace(
            go.Scatter(
                x=[corr2_time],
                y=[pattern['corr2_close']],
                mode='markers+text',
                name=f'Паттерн #{pattern_num}',
                marker=dict(symbol='circle', size=15, color='red', line=dict(width=2, color='darkred')),
                text=['5'],
                textposition='top center',
                textfont=dict(size=14, color='white', family='Arial Black'),
                hovertemplate=f'<b>Паттерн #{pattern_num}: Коррекция 2</b><br>Цена: %{{y:.2f}}<br>Время: %{{x}}<extra></extra>',
                showlegend=False
            )
        )

        # Стрелка: Точка входа
        entry_price = data.loc[entry_time, 'Open']
        fig.add_trace(
            go.Scatter(
                x=[entry_time],
                y=[entry_price],
                mode='markers',
                name=f'Паттерн #{pattern_num}',
                marker=dict(symbol='arrow-up', size=20, color='red', line=dict(width=3, color='darkred')),
                hovertemplate=f'<b>Паттерн #{pattern_num}: ВХОД</b><br>Цена: %{{y:.2f}}<br>Время: %{{x}}<extra></extra>',
                showlegend=False
            )
        )

    # Настраиваем layout
    fig.update_layout(
        title=dict(
            text=f'<b>{strategy_name} - Детальная визуализация паттернов "Дуплет"</b><br><sub>Период: {data.index[0].strftime("%Y-%m-%d")} - {data.index[-1].strftime("%Y-%m-%d")}</sub><br><sub>1=Волна1 старт | 2=Коррекция1 | 3=Волна2 старт | 4=Волна2 пик | 5=Коррекция2 | ↑=Вход</sub>',
            x=0.5,
            xanchor='center',
            font=dict(size=16)
        ),
        xaxis_title='Дата',
        yaxis_title='Цена ($)',
        height=900,
        template='plotly_white',
        hovermode='closest',
        xaxis_rangeslider_visible=False,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01,
            bgcolor="rgba(255, 255, 255, 0.8)",
            bordercolor="black",
            borderwidth=1
        )
    )

    # Сохраняем HTML
    html_file = f"{strategy_name}_pattern_details.html"
    fig.write_html(html_file)
    print(f"[OK] Детальный график паттернов сохранен: {html_file}")

    return html_file
