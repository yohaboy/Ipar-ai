from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import random

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant

from app.schemas.auth import UserRegister, UserLogin, Token, UserResponse
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
)
from app.services.oauth import oauth
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    templates_result = await db.execute(
        select(Agent).where(Agent.is_group_agent == True)
    )
    templates = templates_result.scalars().all()
    if not templates:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No agent templates found to initialize user account",
        )

    if not user_data.google_id and not user_data.password:
        raise HTTPException(status_code=400, detail="Password is required for email registration")

    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password) if user_data.password else None,
        google_id=user_data.google_id,
        age=user_data.age,
        gender=user_data.gender,
        onboarding_completed=False,
    )
    db.add(user)
    await db.flush()

    # Create personal copies of all template agents for this user
    personal_agents = []
    selected_personal_agent = None

    for template in templates:
        # Use template defaults unless it's the selected one
        if template.id == user_data.selected_agent_id:
            name = user_data.agent_name
            age = user_data.agent_age
            category = user_data.agent_category
        else:
            name = template.name
            age = random.randint(user_data.age, user_data.age + 4)
            category = template.category

        pa = Agent(
            name=name,
            gender=template.gender,
            age=age,
            description=template.description,
            is_personal_agent=True,
            is_group_agent=False,
            owner_user_id=user.id,
            category=category,
            affection_level=template.affection_level,
            playfulness=template.playfulness,
            emotional_sensitivity=template.emotional_sensitivity,
            humor_level=template.humor_level,
            attachment_level=template.attachment_level,
            personality_archetype=template.personality_archetype,
            humor_style=template.humor_style,
            communication_pace=template.communication_pace,
            base_system_prompt=template.base_system_prompt,
            group_personality_type=template.group_personality_type,
            is_online=True,
        )
        db.add(pa)
        personal_agents.append(pa)
        if template.id == user_data.selected_agent_id:
            selected_personal_agent = pa

    await db.flush()

    if not selected_personal_agent:
        selected_personal_agent = personal_agents[0]  # Fallback to the first agent

    p_chat = Chat(
        user_id=user.id,
        chat_type=ChatType.PERSONAL,
        title=f"Chat with {selected_personal_agent.name}",
    )
    db.add(p_chat)
    await db.flush()
    db.add(ChatParticipant(chat_id=p_chat.id, agent_id=selected_personal_agent.id))

    # Selection logic for the Group Chat (3 agents, excluding personal)
    # If user is male: 1 male, 2 female
    # If user is female: 2 male, 1 female
    other_agents = [pa for pa in personal_agents if pa.id != selected_personal_agent.id]
    
    needed_m = 1 if user.gender == "male" else 2
    needed_f = 2 if user.gender == "male" else 1
    
    males = [a for a in other_agents if a.gender == "male"]
    females = [a for a in other_agents if a.gender == "female"]
    
    group_selection = []
    
    # Try to pick required count
    selected_males = random.sample(males, min(len(males), needed_m))
    selected_females = random.sample(females, min(len(females), needed_f))
    
    group_selection.extend(selected_males)
    group_selection.extend(selected_females)
    
    # If we have less than 3 (due to gender imbalance), fill from remaining
    remaining = [a for a in other_agents if a not in group_selection]
    while len(group_selection) < 3 and remaining:
        extra = random.choice(remaining)
        group_selection.append(extra)
        remaining.remove(extra)

    g_chat = Chat(user_id=user.id, chat_type=ChatType.GROUP, title="Group chat")
    db.add(g_chat)
    await db.flush()
    for pa in group_selection:
        db.add(ChatParticipant(chat_id=g_chat.id, agent_id=pa.id))

    await db.commit()
    logger.info(
        f"New user {user.email} registered. Auto-created personal chat and group chat with {len(personal_agents)} agents."
    )

    # Create access token
    access_token = create_access_token(data={"sub": str(user.id)})
    return Token(access_token=access_token)


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    from datetime import datetime

    user.last_seen = datetime.utcnow()
    await db.commit()

    logger.info(f"User logged in: {user.email}")

    access_token = create_access_token(data={"sub": user.id})

    return Token(access_token=access_token)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    return current_user


@router.get("/google")
async def google_login(request: Request):
    """Initiate Google OAuth flow."""
    return await oauth.google.authorize_redirect(request, settings.GOOGLE_REDIRECT_URI)


@router.get("/google/callback")
async def google_callback(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Google OAuth callback."""
    try:
        token = await oauth.google.authorize_access_token(request)
    except Exception as e:
        logger.error(f"Google auth failed: {e}")
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/login?error=Google authentication failed")

    user_info = token.get('userinfo')
    if not user_info:
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/login?error=Could not retrieve user info")

    email = user_info.get('email')
    google_id = user_info.get('sub')

    # Check if user exists
    result = await db.execute(select(User).where((User.google_id == google_id) | (User.email == email)))
    user = result.scalar_one_or_none()

    if user:
        # User exists, log them in
        if not user.google_id:
            user.google_id = google_id
            await db.commit()
        
        access_token = create_access_token(data={"sub": str(user.id)})
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/login?token={access_token}")
    else:
        # New user, redirect to register with Google info
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/register?email={email}&google_id={google_id}")
