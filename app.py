from flask import Flask, request, send_file, render_template_string
from io import BytesIO
import tempfile
import os
from svg_turtle import SvgTurtle
import cairosvg

app = Flask(__name__)

def execute_turtle_commands(commands_str, width=600, height=600, animate=False):
    t = SvgTurtle(width, height)
    t.speed(0)
    t.hideturtle()

    lines = [line.strip().lower() for line in commands_str.split('\n') if line.strip() and not line.strip().startswith('#')]

    i = 0
    while i < len(lines):
        line = lines[i]
        parts = line.split()
        if not parts:
            i += 1
            continue

        cmd = parts[0]

        if cmd == 'repeat':
            try:
                repeat_count = int(float(parts[1]))
                sequence = parts[2:]
            except (IndexError, ValueError):
                raise ValueError("repeat needs a number followed by commands, e.g., repeat 4 forward 100 right 90")

            if not sequence:
                raise ValueError("repeat has no commands to execute")

            for _ in range(repeat_count):
                j = 0
                while j < len(sequence):
                    sub_cmd = sequence[j]
                    sub_args = []
                    j += 1

                    while j < len(sequence) and not (sequence[j].isalpha() and sequence[j] not in ['fd', 'bk', 'rt', 'lt']):
                        try:
                            sub_args.append(float(sequence[j]))
                        except ValueError:
                            sub_args.append(sequence[j])
                        j += 1

                    if sub_cmd in ('forward', 'fd'):
                        t.forward(sub_args[0] if sub_args else 50)
                    elif sub_cmd in ('backward', 'bk'):
                        t.backward(sub_args[0] if sub_args else 50)
                    elif sub_cmd in ('right', 'rt'):
                        t.right(sub_args[0] if sub_args else 90)
                    elif sub_cmd in ('left', 'lt'):
                        t.left(sub_args[0] if sub_args else 90)
                    elif sub_cmd in ('pencolor', 'color'):
                        t.pencolor(sub_args[0] if sub_args else 'black')
                    elif sub_cmd in ('pensize', 'width'):
                        t.pensize(sub_args[0] if sub_args else 1)

        else:
            args = []
            for a in parts[1:]:
                try:
                    args.append(float(a))
                except ValueError:
                    args.append(a)

            if cmd in ('forward', 'fd'):
                t.forward(args[0] if args else 50)
            elif cmd in ('backward', 'bk'):
                t.backward(args[0] if args else 50)
            elif cmd in ('right', 'rt'):
                t.right(args[0] if args else 90)
            elif cmd in ('left', 'lt'):
                t.left(args[0] if args else 90)
            elif cmd in ('goto', 'setpos'):
                if len(args) >= 2:
                    t.goto(args[0], args[1])
            elif cmd in ('pencolor', 'color'):
                if args:
                    t.pencolor(args[0])
            elif cmd in ('pensize', 'width'):
                if args:
                    t.pensize(args[0])

        i += 1

    # Capture static SVG
    with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as tmp:
        svg_path = tmp.name
        t.save_as(svg_path)

    with open(svg_path, 'r', encoding='utf-8') as f:
        static_svg = f.read()

    os.unlink(svg_path)

    if not animate:
        return static_svg

    # Create animated version with stroke-dashoffset reveal effect
    animated_svg = static_svg

    # Improve centering and add basic animation attributes
    animated_svg = animated_svg.replace(
        '<svg ',
        '<svg preserveAspectRatio="xMidYMid meet" '
    )

    # Apply stroke animation to all paths (this is a simple global approach)
    # In practice, this will animate all lines somewhat simultaneously
    animated_svg = animated_svg.replace(
        '<path ',
        '<path stroke-dasharray="2000" stroke-dashoffset="2000" fill="none" >'
        '<set attributeName="stroke-dashoffset" to="0" dur="15s" fill="freeze" begin="0s" />'
        '</path><path '
    )[:-6]  # remove extra </path> from last replacement

    # Add a very basic fade-in to the whole drawing
    animated_svg = animated_svg.replace(
        '</svg>',
        '<animate attributeName="opacity" values="0;1" dur="1.5s" fill="freeze" begin="0s" />'
        '</svg>'
    )

    return animated_svg

@app.route('/', methods=['GET', 'POST'])
def home():
    svg_preview = None
    error = None
    commands_input = ''
    animate_checked = False

    if request.method == 'POST':
        commands_input = request.form.get('commands', '')
        animate_checked = 'animate' in request.form
        if commands_input:
            try:
                svg_preview = execute_turtle_commands(commands_input, animate=animate_checked)
            except Exception as e:
                error = str(e)

    html = """
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Turtle Drawer with Live Preview</title>
        <style>
            body {
                font-family: Arial, Helvetica, sans-serif;
                background-color: #f0f4f8;
                margin: 0;
                padding: 20px;
                min-height: 100vh;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: flex-start;
            }
            .container {
                max-width: 800px;
                width: 100%;
                background: white;
                border-radius: 12px;
                box-shadow: 0 4px 20px rgba(0,0,0,0.1);
                padding: 30px;
                margin: 20px auto;
            }
            h1, h2 {
                color: #2c3e50;
                text-align: center;
            }
            textarea {
                width: 100%;
                padding: 16px;
                font-family: 'Courier New', Courier, monospace;
                font-size: 16px;
                border: 1px solid #ccc;
                border-radius: 8px;
                resize: vertical;
                min-height: 180px;
                box-sizing: border-box;
            }
            input[type="submit"], input[type="checkbox"] {
                margin: 10px 0;
            }
            label {
                font-size: 16px;
                margin-left: 8px;
            }
            input[type="submit"] {
                background-color: #3498db;
                color: white;
                padding: 12px 24px;
                border: none;
                border-radius: 6px;
                font-size: 16px;
                cursor: pointer;
                transition: background 0.3s;
            }
            input[type="submit"]:hover {
                background-color: #2980b9;
            }
            .preview-container {
                margin-top: 30px;
                padding: 20px;
                background: #f9f9f9;
                border: 2px dashed #bdc3c7;
                border-radius: 10px;
                text-align: center;
                min-height: 300px;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            svg {
                max-width: 100%;
                max-height: 500px;
                border: 1px solid #ecf0f1;
                background: white;
                box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            }
            .error {
                color: #e74c3c;
                text-align: center;
                margin: 10px 0;
            }
            pre {
                background: #ecf0f1;
                padding: 10px;
                border-radius: 6px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🐢 Turtle Drawer – Live Preview</h1>
            <p style="text-align: center;">Enter commands one per line or use <code>repeat</code> for shapes!</p>
            <pre>repeat 4 forward 100 right 90</pre>

            <form method="post">
                <textarea name="commands" placeholder="Type your turtle commands here...">{{ commands_input }}</textarea><br>
                <input type="checkbox" name="animate" id="animate" value="true" {% if animate_checked %}checked{% endif %}>
                <label for="animate">Animate the drawing (lines reveal over time)</label><br><br>
                <input type="submit" value="Preview Drawing">
            </form>

            {% if error %}
                <p class="error">Error: {{ error }}</p>
            {% endif %}

            {% if svg_preview %}
                <h2>Your Drawing</h2>
                <div class="preview-container">
                    {{ svg_preview | safe }}
                </div>
                <form method="post" action="/download" style="text-align: center; margin-top: 20px;">
                    <input type="hidden" name="commands" value="{{ commands_input }}">
                    <input type="submit" value="Download as PNG (static)">
                </form>
            {% endif %}
        </div>
    </body>
    </html>
    """

    return render_template_string(
        html,
        svg_preview=svg_preview,
        error=error,
        commands_input=commands_input,
        animate_checked=animate_checked
    )

@app.route('/download', methods=['POST'])
def download():
    commands = request.form.get('commands', '')
    if not commands:
        return "No commands", 400

    try:
        # Always get static SVG for download
        svg_str = execute_turtle_commands(commands, animate=False)

        png_io = BytesIO()
        cairosvg.svg2png(bytestring=svg_str.encode('utf-8'), write_to=png_io, output_width=800)
        png_io.seek(0)

        return send_file(
            png_io,
            mimetype='image/png',
            as_attachment=True,
            download_name='turtle_drawing.png'
        )
    except Exception as e:
        return f"Error: {str(e)}", 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
