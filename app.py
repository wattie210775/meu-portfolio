import streamlit as st
import yfinance as yf
import pandas as pd
import requests

st.set_page_config(page_title="Vontobel Consolidado USD", layout="wide")

st.title("📊 Portfólio Global Vontobel (USD)")
st.caption("Atualização híbrida: EUA em tempo real | Internacional & Câmbio via Yahoo Finance")

st.sidebar.header("Configurações")
finnhub_key = st.sidebar.text_input("Insira sua Finnhub API Key", type="password")

@st.cache_data
def carregar_carteira():
    # Esta é a lista dos seus investimentos. Deixei alguns de exemplo baseados no seu relatório.
    return [
        {"ativo": "AAPL", "nome": "Apple Inc.", "tipo": "Equity", "moeda": "USD", "quantidade": 100, "preco_custo": 175.0},
        {"ativo": "AMD", "nome": "Advanced Micro Devices", "tipo": "Equity", "moeda": "USD", "quantidade": 120, "preco_custo": 110.0},
        {"ativo": "NESN.SW", "nome": "Nestlé S.A.", "tipo": "Equity", "moeda": "CHF", "quantidade": 200, "preco_custo": 95.0},
        {"ativo": "ABBN.SW", "nome": "ABB Ltd", "tipo": "Equity", "moeda": "CHF", "quantidade": 500, "preco_custo": 32.0},
    ]

ativos = carregar_carteira()

if not finnhub_key:
    st.warning("⚠️ Por favor, insira sua Finnhub API Key na barra lateral para carregar os dados ao vivo.")
else:
    with st.spinner("Buscando cotações e atualizando portfólio..."):
        try:
            chf_usd_ticker = yf.Ticker("CHFUSD=X")
            cambio_chf = chf_usd_ticker.history(period="1d")['Close'].iloc[-1]
        except:
            cambio_chf = 1.12

        st.sidebar.metric("Câmbio CHF/USD hoje", f"$ {cambio_chf:.4f}")

        lista_tabela = []
        total_ontem_geral = 0.0
        total_hoje_geral = 0.0

        for item in ativos:
            ticker = item["ativo"]
            qtd = item["quantidade"]
            preco_ontem = 0.0
            preco_hoje = 0.0
            
            if item["moeda"] == "USD" and not ticker.endswith(".SW") and item["tipo"] == "Equity":
                try:
                    hist = yf.Ticker(ticker).history(period="2d")
                    preco_ontem = hist['Close'].iloc[-2] if len(hist) > 1 else hist['Close'].iloc[-1]
                except:
                    preco_ontem = item["preco_custo"]

                try:
                    url = f"https://finnhub.io/api/v1/quote?symbol={ticker}&token={finnhub_key}"
                    res = requests.get(url).json()
                    preco_hoje = res.get('c', preco_ontem)
                except:
                    preco_hoje = preco_ontem
            else:
                try:
                    hist = yf.Ticker(ticker).history(period="2d")
                    if len(hist) >= 2:
                        preco_ontem = hist['Close'].iloc[-2]
                        preco_hoje = hist['Close'].iloc[-1]
                    else:
                        preco_hoje = hist['Close'].iloc[-1]
                        preco_ontem = preco_hoje
                except:
                    preco_hoje = item["preco_custo"]
                    preco_ontem = preco_hoje

            if item["moeda"] == "CHF":
                preco_ontem_usd = preco_ontem * cambio_chf
                preco_hoje_usd = preco_hoje * cambio_chf
            else:
                preco_ontem_usd = preco_ontem
                preco_hoje_usd = preco_hoje

            valor_ontem = preco_ontem_usd * qtd
            valor_hoje = preco_hoje_usd * qtd
            variacao_valor = valor_hoje - valor_ontem
            variacao_pct = ((preco_hoje_usd / preco_ontem_usd) - 1) * 100 if preco_ontem_usd > 0 else 0.0

            total_ontem_geral += valor_ontem
            total_hoje_geral += valor_hoje

            lista_tabela.append({
                "Ativo": ticker,
                "Nome": item["nome"],
                "Classe": item["tipo"],
                "Qtd": qtd,
                "Preço Ontem (USD)": f"$ {preco_ontem_usd:.2f}",
                "Preço Atual (USD)": f"$ {preco_hoje_usd:.2f}",
                "Valor Ontem (USD)": valor_ontem,
                "Valor Atual (USD)": valor_hoje,
                "Var. ($)": variacao_valor,
                "Var. (%)": variacao_pct
            })

        var_total_usd = total_hoje_geral - total_ontem_geral
        var_total_pct = ((total_hoje_geral / total_ontem_geral) - 1) * 100 if total_ontem_geral > 0 else 0.0

        col1, col2, col3 = st.columns(3)
        col1.metric("Patrimônio Ontem (Fechamento)", f"$ {total_ontem_geral:,.2f}")
        
        seta = "🔼" if var_total_usd >= 0 else "🔽"
        col2.metric("Variação Diária Atual", f"{seta} $ {var_total_usd:,.2f}", f"{var_total_pct:.2f}%")
        col3.metric("Patrimônio Agora (USD)", f"$ {total_hoje_geral:,.2f}")

        st.markdown("---")

        df = pd.DataFrame(lista_tabela)
        
        def formatar_setas(val):
            if val > 0: return f"🔼 +$ {val:,.2f}"
            elif val < 0: return f"🔽 -$ {abs(val):,.2f}"
            return f"$ {val:,.2f}"

        df["Var. ($)"] = df["Var. ($)"].apply(formatar_setas)
        df["Var. (%)"] = df["Var. (%)"].apply(lambda x: f"{x:+.2f}%")
        df["Valor Ontem (USD)"] = df["Valor Ontem (USD)"].apply(lambda x: f"$ {x:,.2f}")
        df["Valor Atual (USD)"] = df["Valor Atual (USD)"].apply(lambda x: f"$ {x:,.2f}")

        st.dataframe(df, use_container_width=True)
