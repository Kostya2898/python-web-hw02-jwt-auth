from fastapi import FastAPI

from .routers import auth, categories, exchanges, skills, stats, users

app = FastAPI(
    title="SkillSwap API",
    description="Платформа для обміну навичками між користувачами",
    version="1.3.0",
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(skills.router)
app.include_router(categories.router)
app.include_router(exchanges.router)
app.include_router(stats.router)


@app.get("/", tags=["root"])
def root():
    return {"project": "SkillSwap", "docs": "/docs"}
