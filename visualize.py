"""
Модуль для визуализации результатов бэктестинга
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime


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

    # Добавляем маркеры сделок
    if not trades_df.empty:
        # Покупки
        if 'EntryTime' in trades_df.columns:
            entry_times = pd.to_datetime(trades_df['EntryTime'])
            entry_prices = trades_df['EntryPrice'].values

            fig.add_trace(
                go.Scatter(
                    x=entry_times,
                    y=entry_prices,
                    mode='markers',
                    name='Вход (Buy)',
                    marker=dict(symbol='triangle-up', size=12, color='green'),
                    showlegend=True
                ),
                row=3, col=1
            )

        # Продажи
        if 'ExitTime' in trades_df.columns:
            exit_times = pd.to_datetime(trades_df['ExitTime'])
            exit_prices = trades_df['ExitPrice'].values

            fig.add_trace(
                go.Scatter(
                    x=exit_times,
                    y=exit_prices,
                    mode='markers',
                    name='Выход (Sell)',
                    marker=dict(symbol='triangle-down', size=12, color='red'),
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

    # Добавляем статистику в аннотации
    annotations = []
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
