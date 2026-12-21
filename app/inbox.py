"""Old entry point, kept so old links work: it runs the app, app/app.py, which opens on Home."""
exec(compile(open(__import__("pathlib").Path(__file__).with_name("app.py")).read(), "app.py", "exec"))
