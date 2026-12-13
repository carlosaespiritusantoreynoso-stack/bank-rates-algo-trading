# Results summary (generated 2026-12-13 21:38)
Test period: 2023-09-14 -> 2026-10-29 | 7850 test rows

## Target
| rows | labelled_rows | share_positive | median_growth_30d | q25 | q75 |
|---|---|---|---|---|---|
| 52700 | 52400 | 0.586 | 1.018 | 0.957 | 1.072 |

## Top correlations with the target
| index | corr | abs_corr |
|---|---|---|
| dgs10 | -0.093 | 0.093 |
| cpi_yoy | -0.063 | 0.063 |
| curve_10y_1y | -0.051 | 0.051 |
| fedfunds_chg_3m | 0.048 | 0.048 |
| dgs10_chg_30d | -0.045 | 0.045 |
| spx_vol_20d | -0.031 | 0.031 |
| rsi14 | -0.030 | 0.030 |
| drawdown_252 | -0.026 | 0.026 |
| hl_range | -0.026 | 0.026 |
| vol_20d | -0.025 | 0.025 |
| dgs1 | -0.025 | 0.025 |
| sma200_ratio | -0.025 | 0.025 |
| unrate | 0.021 | 0.021 |
| rel_spx_30d | -0.021 | 0.021 |
| kbe_growth_30d | -0.021 | 0.021 |

## Vector simulation sim1 (every signal, $100, 0.2% fees)
| strategy | prediction | trades | win_rate | avg_ret_30d | gross_rev | fees | net_rev | avg_trades_per_day | capital_needed | CAGR |
|---|---|---|---|---|---|---|---|---|---|---|
| sim1_all_signals | pred_base_always | 7850 | 0.656 | 0.036 | 28437.781 | 1570 | 26867.781 | 10.000 | 30000 | 1.227 |
| sim1_all_signals | pred_base_momentum | 5068 | 0.642 | 0.030 | 15156.614 | 1013.600 | 14143.014 | 7.497 | 30000 | 1.132 |
| sim1_all_signals | pred_lr_55 | 993 | 0.861 | 0.102 | 10131.565 | 198.600 | 9932.965 | 5.426 | 27000 | 1.105 |
| sim1_all_signals | pred_dt_55 | 2057 | 0.729 | 0.049 | 10131.478 | 411.400 | 9720.078 | 5.005 | 27000 | 1.103 |
| sim1_all_signals | pred_dt_65 | 2057 | 0.729 | 0.049 | 10131.478 | 411.400 | 9720.078 | 5.005 | 27000 | 1.103 |
| sim1_all_signals | pred_lr_60 | 628 | 0.932 | 0.119 | 7489.083 | 125.600 | 7363.483 | 4.618 | 21000 | 1.101 |
| sim1_all_signals | pred_lr_65 | 335 | 0.973 | 0.136 | 4544.520 | 67.000 | 4477.520 | 3.764 | 15000 | 1.087 |
| sim1_all_signals | pred_rf_55 | 363 | 0.810 | 0.068 | 2483.172 | 72.600 | 2410.572 | 4.221 | 21000 | 1.035 |
| sim1_all_signals | pred_rf_60 | 67 | 0.925 | 0.104 | 694.482 | 13.400 | 681.082 | 3.941 | 15000 | 1.014 |
| sim1_all_signals | pred_ens_rf_lr_60 | 52 | 1.000 | 0.123 | 638.727 | 10.400 | 628.327 | 4.000 | 24000 | 1.008 |
| sim1_all_signals | pred_rf_65 | 4 | 1.000 | 0.190 | 75.908 | 0.800 | 75.108 | 1.333 | 4500 | 1.005 |

## Vector simulation sim2 (top 3 per day)
| strategy | prediction | trades | win_rate | avg_ret_30d | gross_rev | fees | net_rev | avg_trades_per_day | capital_needed | CAGR |
|---|---|---|---|---|---|---|---|---|---|---|
| sim2_top3_per_day | pred_base_always | 2355 | 0.658 | 0.033 | 7801.395 | 471 | 7330.395 | 3.000 | 9000 | 1.210 |
| sim2_top3_per_day | pred_base_momentum | 1952 | 0.652 | 0.029 | 5724.023 | 390.400 | 5333.623 | 2.888 | 9000 | 1.161 |
| sim2_top3_per_day | pred_dt_55 | 960 | 0.738 | 0.055 | 5245.123 | 192 | 5053.123 | 2.336 | 9000 | 1.153 |
| sim2_top3_per_day | pred_dt_65 | 960 | 0.738 | 0.055 | 5245.123 | 192 | 5053.123 | 2.336 | 9000 | 1.153 |
| sim2_top3_per_day | pred_lr_55 | 491 | 0.839 | 0.100 | 4893.746 | 98.200 | 4795.546 | 2.683 | 9000 | 1.147 |
| sim2_top3_per_day | pred_lr_60 | 338 | 0.905 | 0.119 | 4009.666 | 67.600 | 3942.066 | 2.485 | 9000 | 1.123 |
| sim2_top3_per_day | pred_lr_65 | 210 | 0.967 | 0.135 | 2844.786 | 42.000 | 2802.786 | 2.360 | 9000 | 1.091 |
| sim2_top3_per_day | pred_rf_55 | 198 | 0.823 | 0.070 | 1390.495 | 39.600 | 1350.895 | 2.302 | 9000 | 1.046 |
| sim2_top3_per_day | pred_rf_60 | 38 | 0.895 | 0.105 | 398.840 | 7.600 | 391.240 | 2.235 | 9000 | 1.014 |
| sim2_top3_per_day | pred_ens_rf_lr_60 | 25 | 1.000 | 0.138 | 345.894 | 5.000 | 340.894 | 1.923 | 9000 | 1.012 |
| sim2_top3_per_day | pred_rf_65 | 4 | 1.000 | 0.190 | 75.908 | 0.800 | 75.108 | 1.333 | 4500 | 1.005 |

## Exact simulation (reinvestment, stop-loss 8%, max 3 new positions/day)
| CAGR | Sharpe | MaxDrawdown | final_value | prediction | trades | win_rate | avg_exposure |
|---|---|---|---|---|---|---|---|
| 1.249 | 5.302 | -0.136 | 20031.211 | pred_base_always | 2355 | 0.632 | 0.960 |
| 1.199 | 5.382 | -0.079 | 17629.046 | pred_base_momentum | 1952 | 0.639 | 0.813 |
| 1.169 | 6.006 | -0.039 | 16270.808 | pred_dt_55 | 960 | 0.713 | 0.404 |
| 1.169 | 6.006 | -0.039 | 16270.808 | pred_dt_65 | 960 | 0.713 | 0.404 |
| 1.150 | 5.163 | -0.012 | 15490.539 | pred_lr_55 | 491 | 0.780 | 0.203 |
| 1.126 | 4.919 | -0.009 | 14491.157 | pred_lr_60 | 338 | 0.843 | 0.141 |
| 1.093 | 4.314 | -0.004 | 13196.212 | pred_lr_65 | 210 | 0.924 | 0.088 |
| 1.043 | 2.757 | -0.019 | 11397.420 | pred_rf_55 | 198 | 0.768 | 0.079 |
| 1.014 | 1.850 | -0.002 | 10437.400 | pred_rf_60 | 38 | 0.895 | 0.015 |
| 1.012 | 1.825 | -0.000 | 10380.725 | pred_ens_rf_lr_60 | 25 | 1.000 | 0.011 |
| 1.003 | 0.959 | 0.000 | 10083.285 | pred_rf_65 | 4 | 1.000 | 0.002 |

## Benchmarks (buy & hold, same period)
| benchmark | CAGR | Sharpe | MaxDrawdown | final_value |
|---|---|---|---|---|
| ^GSPC | 1.188 | 1.238 | -0.189 | 7720.390 |
| XLF | 1.188 | 1.157 | -0.155 | 56.940 |
| KBE | 1.223 | 0.940 | -0.260 | 66.460 |

## Chosen strategy: `pred_dt_55`

Precision by bank:
| Ticker | signals | precision | avg_ret_30d |
|---|---|---|---|
| GS | 190 | 0.853 | 0.067 |
| MS | 198 | 0.838 | 0.064 |
| JPM | 296 | 0.777 | 0.045 |
| TFC | 239 | 0.753 | 0.050 |
| WFC | 218 | 0.725 | 0.054 |
| BAC | 205 | 0.702 | 0.039 |
| PNC | 187 | 0.684 | 0.044 |
| COF | 136 | 0.676 | 0.050 |
| C | 152 | 0.645 | 0.041 |
| USB | 236 | 0.602 | 0.040 |

Precision by month:
| Month | signals | precision | avg_ret_30d |
|---|---|---|---|
| November | 25 | 1.000 | 0.183 |
| May | 290 | 0.924 | 0.087 |
| October | 256 | 0.871 | 0.115 |
| August | 236 | 0.814 | 0.041 |
| June | 211 | 0.791 | 0.063 |
| December | 113 | 0.779 | 0.044 |
| September | 393 | 0.654 | 0.039 |
| April | 28 | 0.643 | 0.019 |
| July | 249 | 0.594 | 0.014 |
| March | 29 | 0.586 | 0.022 |
| January | 162 | 0.451 | -0.017 |
| February | 65 | 0.369 | -0.046 |

> CAGR columns are growth factors (1.10 = +10% per year). Strategy choice was made on the test period, so results are optimistic; the real test is the forward (live) use of the signals. Sharpe/drawdown of the exact simulation are computed on REALISED equity (it only moves when a position closes), so they are smoother than a mark-to-market curve and NOT directly comparable with the buy-and-hold benchmarks; compare CAGR first.