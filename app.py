
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import time
import base64

# --- CONFIGURATION ---
st.set_page_config(
    page_title="THE STRAT ARCADE",
    page_icon="🕹️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- NEON ARCADE CSS ---
st.markdown("""
<style>
    /* IMPORT FONTS */
    @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');

    /* GLOBAL THEME */
    .stApp {
        background-color: #050510;
        color: #e0e0e0;
        font-family: 'VT323', monospace;
    }

    h1, h2, h3 {
        font-family: 'Press Start 2P', cursive;
        color: #ff00ff;
        text-shadow: 4px 4px 0px #000, -2px -2px 0px #00ffff;
        margin-bottom: 20px;
    }
    
    .big-text {
        font-size: 24px;
        color: #00ffff;
    }

    /* BUTTONS */
    .stButton > button {
        background-color: #000000;
        color: #00ff00;
        border: 2px solid #00ff00;
        font-family: 'Press Start 2P', cursive;
        font-size: 14px;
        text-transform: uppercase;
        padding: 10px 20px;
        transition: all 0.1s;
        box-shadow: 0 0 10px #00ff00;
    }

    .stButton > button:hover {
        background-color: #00ff00;
        color: #000000;
        box-shadow: 0 0 20px #00ff00, inset 0 0 10px #000;
    }

    .stButton > button:active {
        transform: translateY(2px);
    }
    
    /* CRT EFFECT OVERLAY */
    .crt::before {
        content: " ";
        display: block;
        position: fixed;
        top: 0;
        left: 0;
        bottom: 0;
        right: 0;
        background: linear-gradient(rgba(18, 16, 16, 0) 50%, rgba(0, 0, 0, 0.25) 50%), linear-gradient(90deg, rgba(255, 0, 0, 0.06), rgba(0, 255, 0, 0.02), rgba(0, 0, 255, 0.06));
        z-index: 2;
        background-size: 100% 2px, 3px 100%;
        pointer-events: none;
    }
    
    /* UTILS */
    .neon-box {
        border: 2px solid #ff00ff;
        box-shadow: 0 0 15px #ff00ff;
        padding: 20px;
        background: #111;
        margin-bottom: 20px;
    }
    
    .status-bar {
        font-family: 'Press Start 2P';
        font-size: 12px;
        color: #ffff00;
        padding: 10px;
        border-bottom: 2px solid #ffff00;
        margin-bottom: 20px;
    }

</style>
<div class="crt"></div>
""", unsafe_allow_html=True)

# --- SESSION STATE ---
if 'state' not in st.session_state:
    st.session_state.state = 'SPLASH' # SPLASH, TUTORIAL, GAME
if 'level' not in st.session_state:
    st.session_state.level = 1
if 'xp' not in st.session_state:
    st.session_state.xp = 0
if 'tutorial_step' not in st.session_state:
    st.session_state.tutorial_step = 0

# --- SOUND ENGINE (Simple HTML Audio) ---
def play_sound(type):
    # Base64 encoded simple beeps (placeholders)
    # Ideally, we would generate these or load small mp3s. 
    # For MVP, using short silent placeholders or minimal data URIs if possible.
    # To properly work without external files, we skip actual binary data here 
    # and just show a visual indicator or use a very short beep if available.
    pass 

# --- SIDEBAR CONFIG ---
with st.sidebar:
    st.markdown("## ⚙️ SETTINGS")
    
    game_mode = st.radio(
        "TRAINING MODE",
        ["MIXED ARCADE (Balanced)", "INSIDE BARS ONLY", "DIRECTIONAL (2U/2D)", "OUTSIDE BARS (3)"],
        index=0
    )
    
    st.markdown("---")
    show_debug = st.checkbox("Show Debug Info", value=False)
    
    st.markdown("---")
    if st.button("RESET PROGRESS"):
        st.session_state.level = 1
        st.session_state.xp = 0
        st.session_state.streak = 0
        st.session_state.state = 'SPLASH'
        st.rerun()

# --- CHART ENGINE ---
def generate_candle_data(n=5, target_type=None):
    # Generate context (n-1 candles)
    time_arr = np.arange(n)
    
    # Context: Random walk
    open_p = 100 + np.cumsum(np.random.randn(n) * 1.5)
    close_p = open_p + np.random.randn(n) * 1.5
    high_p = np.maximum(open_p, close_p) + np.abs(np.random.randn(n))
    low_p = np.minimum(open_p, close_p) - np.abs(np.random.randn(n))
    
    # Fix the Last Candle based on Target Type
    if target_type:
        prev_h = high_p[-2]
        prev_l = low_p[-2]
        volatility = prev_h - prev_l
        if volatility < 0.5: volatility = 1.0 # Min vol
        
        # Base setup for last candle
        curr_open = close_p[-2] # Open near prev close
        
        # Determine strict High/Low requirements
        req_h, req_l = 0, 0
        
        if target_type == '1':
            # INSIDE: High < PrevHigh, Low > PrevLow
            margin = volatility * 0.1
            req_h = prev_h - margin
            req_l = prev_l + margin
            if req_h <= req_l: # Failsafe for tight candles
                mid = (prev_h + prev_l) / 2
                req_h = mid + 0.25
                req_l = mid - 0.25
                
        elif target_type == '2U':
            # UP: High > PrevHigh, Low > PrevLow
            req_h = prev_h + (volatility * 0.5)
            req_l = prev_l + (volatility * 0.1) 
            
        elif target_type == '2D':
            # DOWN: Low < PrevLow, High < PrevHigh
            req_l = prev_l - (volatility * 0.5)
            req_h = prev_h - (volatility * 0.1)
            
        elif target_type == '3':
            # OUTSIDE: High > PrevHigh, Low < PrevLow
            req_h = prev_h + (volatility * 0.2)
            req_l = prev_l - (volatility * 0.2)
            
        # Apply High/Low
        high_p[-1] = req_h
        low_p[-1] = req_l
        
        # Generate Body within Range
        is_green = np.random.random() > 0.5
        range_len = req_h - req_l
        
        # Body logic to look realistic
        if is_green:
            curr_close = req_l + (range_len * np.random.uniform(0.6, 0.9))
            curr_open = req_l + (range_len * np.random.uniform(0.1, 0.4))
        else:
            curr_open = req_l + (range_len * np.random.uniform(0.6, 0.9))
            curr_close = req_l + (range_len * np.random.uniform(0.1, 0.4))
            
        open_p[-1] = curr_open
        close_p[-1] = curr_close

    df = pd.DataFrame({
        'time': time_arr,
        'open': open_p,
        'high': high_p,
        'low': low_p,
        'close': close_p
    })
    
    return df, target_type

def plot_candles(df):
    fig = go.Figure(data=[go.Candlestick(
        x=df['time'],
        open=df['open'],
        high=df['high'],
        low=df['low'],
        close=df['close'],
        increasing_line_color='#ff00ff', # Neon Pink
        decreasing_line_color='#39ff14', # Neon Green
        line_width=2
    )])
    
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis_rangeslider_visible=False,
        showlegend=False,
        margin=dict(l=20, r=20, t=20, b=20),
        height=400,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=True, gridcolor='#222', zeroline=False, showticklabels=True)
    )
    return fig

# --- SCREENS ---

def splash_screen():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align: center;'>THE STRAT<br>ARCADE</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #00ffff;' class='big-text'>Train your eyes. Level up.<br>Become Inevitable.</p>", unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("PRESS START", use_container_width=True):
            st.session_state.state = 'TUTORIAL'
            st.rerun()

def tutorial_screen():
    st.markdown("<div class='status-bar'>TUTORIAL MODE | STEP 1/3</div>", unsafe_allow_html=True)
    
    st.markdown("## TOPIC: THE INSIDE BAR (1)")
    
    # Persist tutorial chart
    if 'tutorial_chart' not in st.session_state:
        # Force '1' for tutorial
        df, _ = generate_candle_data(n=5, target_type='1')
        st.session_state.tutorial_chart = df
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("<div class='neon-box'>", unsafe_allow_html=True)
        st.plotly_chart(plot_candles(st.session_state.tutorial_chart), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col2:
        st.info("An Inside Bar (1) stays completely within the range of the previous candle.")
        st.markdown("Does the last candle break the high or low of the previous one?")
        
        if st.button("NO - It's Inside (1)", key="ans1"):
            st.balloons()
            st.success("CORRECT! That is a 1 Bar.")
            time.sleep(1.5)
            st.session_state.state = 'GAME'
            # Clear tutorial chart for next time
            if 'tutorial_chart' in st.session_state:
                del st.session_state.tutorial_chart
            st.rerun()
            
        if st.button("YES - It broke out (2/3)", key="ans2"):
            st.error("Look closer! The high is lower, and the low is higher.")

def game_screen():
    # HUD
    st.markdown(f"""
    <div class='status-bar'>
        LEVEL {st.session_state.level} | XP {st.session_state.xp} | STREAK 🔥 {st.session_state.get('streak', 0)}
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("## IDENTIFY THE PATTERN")
    
    # --- SAMPLER LOGIC ---
    if 'game_target' not in st.session_state:
        # Determine target based on mode
        if "MIXED" in game_mode:
            st.session_state.game_target = np.random.choice(['1', '2U', '2D', '3'])
        elif "INSIDE" in game_mode:
            st.session_state.game_target = '1'
        elif "DIRECTIONAL" in game_mode:
            st.session_state.game_target = np.random.choice(['2U', '2D'])
        elif "OUTSIDE" in game_mode:
            st.session_state.game_target = '3'
        
        # Generate chart
        df, target = generate_candle_data(n=6, target_type=st.session_state.game_target)
        st.session_state.game_chart = df
    
    # --- DEBUG DISPLAY ---
    if show_debug:
        st.markdown(f"""
        <div style='border: 1px dashed orange; padding: 10px; color: orange;'>
        DEBUG MODE ON:<br>
        Target Type: <b>{st.session_state.game_target}</b><br>
        Mode: {game_mode}<br>
        Last Close: {st.session_state.game_chart['close'].iloc[-1]:.2f}
        </div>
        """, unsafe_allow_html=True)

    st.plotly_chart(plot_candles(st.session_state.game_chart), use_container_width=True)
    
    cols = st.columns(4)
    
    # Dynamic Button Logic
    target = st.session_state.game_target
    
    def check_answer(user_ans):
        if user_ans == target:
            st.session_state.xp += 10
            st.session_state.streak = st.session_state.get('streak', 0) + 1
            st.success(f"CORRECT! It is a {target} Bar! +10 XP")
            time.sleep(1.0)
            # Reset for next round
            del st.session_state.game_target
            del st.session_state.game_chart
            st.rerun()
        else:
            st.error(f"WRONG! It was a {target} Bar. Try again!")
            st.session_state.streak = 0
            # Don't reset chart on wrong answer, let them see
            
    if cols[0].button("1 (Inside)"):
        check_answer('1')
        
    if cols[1].button("2U (Up)"):
        check_answer('2U')
        
    if cols[2].button("2D (Down)"):
        check_answer('2D')
        
    if cols[3].button("3 (Outside)"):
        check_answer('3')

# --- MAIN LOOP ---
if st.session_state.state == 'SPLASH':
    splash_screen()
elif st.session_state.state == 'TUTORIAL':
    tutorial_screen()
elif st.session_state.state == 'GAME':
    game_screen()
