 python-stock-market-scanner

A Python-based stock market scanner that analyzes multiple equities and identifies
stocks in healthy uptrends using technical indicators.

 Overview
This project scans selected stocks and applies rule-based technical analysis to
determine whether each stock is currently in a strong upward trend. The goal is
to practice combining Python programming with financial market analysis.

 Features
- Scans multiple stocks (TSLA, NVDA, SPY, AVGO)
- Calculates SMA (20, 50, 200)
- Uses RSI to measure momentum
- Applies volume confirmation
- Generates BUY / NO BUY signals
- Ranks stocks by trend strength
- Saves results to CSV files
- Logs daily scan history
- Tracks status changes between runs

How It Works
The program downloads historical price data using `yfinance`, calculates
technical indicators with `pandas`, and evaluates each stock using consistent
rules.

A BUY signal requires:
- SMA 20 > SMA 50
- RSI < 70
- Price above SMA 200
- Volume at or above the 20-day average

Technologies Used
- Python
- pandas
- yfinance

 How to Run
1. Install dependencies:
2. Run the Scanner:
   
Example Output
The program prints analysis results to the terminal and saves CSV files containing
ranked scan results and daily logs.

Disclaimer
This project is for educational purposes only and does not constitute financial
or Investment Advice. 
