"""
celebrations.py
----------------
Purchase celebration effects:
  - Single item purchase   -> st.balloons() + a happy chime sound + congrats message
  - Bulk purchase (qty>=10) -> on-screen firecracker/confetti burst + a
                                cracker sound + a bigger congrats message

Sounds are pre-generated WAV files (see data/generate_sounds.py) that are
base64-embedded and autoplayed via a tiny invisible HTML <audio> element,
since Streamlit has no native audio-with-visual-effect combo.
"""

import base64
import os
import streamlit.components.v1 as components
import streamlit as st

SOUND_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "sounds")


def _audio_b64(filename: str) -> str:
    path = os.path.join(SOUND_DIR, filename)
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _play_sound(filename: str, key: str):
    b64 = _audio_b64(filename)
    components.html(
        f"""
        <audio autoplay style="display:none">
            <source src="data:audio/wav;base64,{b64}" type="audio/wav">
        </audio>
        """,
        height=0,
        width=0,
    )


def _cracker_burst_html():
    """A short canvas-based firecracker / confetti burst animation."""
    return """
    <div style="position:relative;height:260px;width:100%;overflow:hidden;">
      <canvas id="crackerCanvas" style="width:100%;height:260px;display:block;"></canvas>
    </div>
    <script>
    (function() {
        const canvas = document.getElementById('crackerCanvas');
        const ctx = canvas.getContext('2d');
        const dpr = window.devicePixelRatio || 1;
        const W = canvas.clientWidth, H = 260;
        canvas.width = W * dpr; canvas.height = H * dpr;
        ctx.scale(dpr, dpr);

        const colors = ['#ff595e','#ffca3a','#8ac926','#1982c4','#6a4c93','#ff9933','#22c55e'];
        let particles = [];

        function burst(cx, cy) {
            for (let i = 0; i < 45; i++) {
                const angle = Math.random() * Math.PI * 2;
                const speed = 2 + Math.random() * 5;
                particles.push({
                    x: cx, y: cy,
                    vx: Math.cos(angle) * speed,
                    vy: Math.sin(angle) * speed,
                    life: 60 + Math.random() * 30,
                    color: colors[Math.floor(Math.random()*colors.length)],
                    size: 2 + Math.random() * 3
                });
            }
        }

        burst(W*0.25, H*0.35);
        setTimeout(() => burst(W*0.75, H*0.3), 180);
        setTimeout(() => burst(W*0.5, H*0.5), 380);
        setTimeout(() => burst(W*0.2, H*0.6), 600);
        setTimeout(() => burst(W*0.8, H*0.65), 780);

        let frame = 0;
        function animate() {
            frame++;
            ctx.clearRect(0, 0, W, H);
            particles.forEach(p => {
                p.x += p.vx; p.y += p.vy; p.vy += 0.06; p.life -= 1;
                ctx.globalAlpha = Math.max(p.life / 90, 0);
                ctx.fillStyle = p.color;
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.size, 0, Math.PI*2);
                ctx.fill();
            });
            ctx.globalAlpha = 1;
            particles = particles.filter(p => p.life > 0);
            if (frame < 260) requestAnimationFrame(animate);
        }
        animate();
    })();
    </script>
    """


def celebrate_single_purchase(product_name: str):
    """Balloons + happy sound + congrats message for a single-unit order."""
    st.balloons()
    _play_sound("happy_chime.wav", key="single")
    st.success(f"🎉 Congratulations! Your order for **{product_name}** is confirmed. Enjoy your new purchase!")


def celebrate_bulk_purchase(product_name: str, quantity: int):
    """Crackers + cracker sound + bigger congrats message for bulk orders."""
    components.html(_cracker_burst_html(), height=270)
    _play_sound("cracker_burst.wav", key="bulk")
    st.success(
        f"🎆🎉 Massive Congratulations! Your BULK order of **{quantity} x {product_name}** is confirmed. "
        f"Thank you for shopping in bulk with us!"
    )
