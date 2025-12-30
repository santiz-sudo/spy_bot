import asyncio
import random
import html
import time
import json
import logging
import redis.asyncio as redis
from typing import Dict, List, Optional, Any, Callable, Awaitable

from aiogram import Bot, Dispatcher, types, F, BaseMiddleware
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile, Message, CallbackQuery, TelegramObject
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramAPIError, TelegramRetryAfter

# --- НАСТРОЙКА ЛОГИРОВАНИЯ ---
logger = logging.getLogger("SpyBot")
logger.setLevel(logging.INFO)

formatter = logging.Formatter(
    '%(asctime)s - %(levelname)s - [%(name)s] %(message)s',
    datefmt='%H:%M:%S'
)

# --- ФИЛЬТР: пропускаем ТОЛЬКО уровни НИЖЕ ERROR ---
class InfoOnlyFilter(logging.Filter):
    def filter(self, record):
        return record.levelno < logging.ERROR

# --- INFO лог ---
info_handler = logging.FileHandler('info.log', encoding='utf-8')
info_handler.setLevel(logging.INFO)
info_handler.setFormatter(formatter)
info_handler.addFilter(InfoOnlyFilter())

# --- ERROR лог ---
error_handler = logging.FileHandler('error.log', encoding='utf-8')
error_handler.setLevel(logging.ERROR)
error_handler.setFormatter(formatter)

# --- подключаем ---
logger.addHandler(info_handler)
logger.addHandler(error_handler)

# --- КОНФИГУРАЦИЯ ---
API_TOKEN = "8521715252:AAFh-j8CFj7994Hq5GtLvFKi8AcWUE7z9Tc"
REDIS_URL = "redis://localhost:6379/0"

# Тайминги
TIME_FIRST_MSG = 25
TIME_DISCUSSION = 25
TIME_VOTING = 25
TIME_AUTOSTART = 30
DELETE_INTERVAL = 0.1  # Защита от флуда при удалении

CARDS = {
    "Knight": "cards/knight.png",
    "Archers": "cards/archers.png",
    "Goblins": "cards/goblins.png",
    "Giant": "cards/giant.png",
    "P.E.K.K.A": "cards/p.e.k.k.a.png",
    "Minions": "cards/minions.png",
    "Balloon": "cards/balloon.png",
    "Witch": "cards/witch.png",
    "Barbarians": "cards/barbarians.png",
    "Golem": "cards/golem.png",
    "Skeletons": "cards/skeletons.png",
    "Valkyrie": "cards/valkyrie.png",
    "Skeleton Army": "cards/skeleton_army.png",
    "Bomber": "cards/bomber.png",
    "Musketeer": "cards/musketeer.png",
    "Baby Dragon": "cards/baby_dragon.png",
    "Prince": "cards/prince.png",
    "Wizard": "cards/wizard.png",
    "Mini P.E.K.K.A": "cards/mini_p.e.k.k.a.png",
    "Spear Goblins": "cards/spear_goblins.png",
    "Giant Skeleton": "cards/giant_skeleton.png",
    "Hog Rider": "cards/hog_rider.png",
    "Minion Horde": "cards/minion_horde.png",
    "Ice Wizard": "cards/ice_wizard.png",
    "Royal Giant": "cards/royal_giant.png",
    "Guards": "cards/guards.png",
    "Princess": "cards/princess.png",
    "Dark Prince": "cards/dark_prince.png",
    "Three Musketeers": "cards/three_musketeers.png",
    "Lava Hound": "cards/lava_hound.png",
    "Ice Spirit": "cards/ice_spirit.png",
    "Fire Spirit": "cards/fire_spirit.png",
    "Miner": "cards/miner.png",
    "Sparky": "cards/sparky.png",
    "Bowler": "cards/bowler.png",
    "Lumberjack": "cards/lumberjack.png",
    "Battle Ram": "cards/battle_ram.png",
    "Inferno Dragon": "cards/inferno_dragon.png",
    "Ice Golem": "cards/ice_golem.png",
    "Mega Minion": "cards/mega_minion.png",
    "Dart Goblin": "cards/dart_goblin.png",
    "Goblin Gang": "cards/goblin_gang.png",
    "Electro Wizard": "cards/electro_wizard.png",
    "Elite Barbarians": "cards/elite_barbarians.png",
    "Hunter": "cards/hunter.png",
    "Executioner": "cards/executioner.png",
    "Bandit": "cards/bandit.png",
    "Royal Recruits": "cards/royal_recruits.png",
    "Night Witch": "cards/night_witch.png",
    "Bats": "cards/bats.png",
    "Royal Ghost": "cards/royal_ghost.png",
    "Ram Rider": "cards/ram_rider.png",
    "Zappies": "cards/zappies.png",
    "Rascals": "cards/rascals.png",
    "Cannon Cart": "cards/cannon_cart.png",
    "Mega Knight": "cards/mega_knight.png",
    "Skeleton Barrel": "cards/skeleton_barrel.png",
    "Flying Machine": "cards/flying_machine.png",
    "Wall Breakers": "cards/wall_breakers.png",
    "Royal Hogs": "cards/royal_hogs.png",
    "Goblin Giant": "cards/goblin_giant.png",
    "Fisherman": "cards/fisherman.png",
    "Magic Archer": "cards/magic_archer.png",
    "Electro Dragon": "cards/electro_dragon.png",
    "Firecracker": "cards/firecracker.png",
    "Mighty Miner": "cards/mighty_miner.png",
    "Elixir Golem": "cards/elixir_golem.png",
    "Battle Healer": "cards/battle_healer.png",
    "Skeleton King": "cards/skeleton_king.png",
    "Archer Queen": "cards/archer_queen.png",
    "Golden Knight": "cards/golden_knight.png",
    "Monk": "cards/monk.png",
    "Skeleton Dragons": "cards/skeleton_dragons.png",
    "Mother Witch": "cards/mother_witch.png",
    "Electro Spirit": "cards/electro_spirit.png",
    "Electro Giant": "cards/electro_giant.png",
    "Phoenix": "cards/phoenix.png",
    "Little Prince": "cards/little_prince.png",
    "Goblin Demolisher": "cards/goblin_demolisher.png",
    "Goblin Machine": "cards/goblin_machine.png",
    "Suspicious Bush": "cards/suspicious_bush.png",
    "Goblinstein": "cards/goblinstein.png",
    "Rune Giant": "cards/rune_giant.png",
    "Berserker": "cards/berserker.png",
    "Boss Bandit": "cards/boss_bandit.png",
    "Cannon": "cards/cannon.png",
    "Goblin Hut": "cards/goblin_hut.png",
    "Mortar": "cards/mortar.png",
    "Inferno Tower": "cards/inferno_tower.png",
    "Bomb Tower": "cards/bomb_tower.png",
    "Barbarian Hut": "cards/barbarian_hut.png",
    "Tesla": "cards/tesla.png",
    "Elixir Collector": "cards/elixir_collector.png",
    "X-Bow": "cards/x-bow.png",
    "Tombstone": "cards/tombstone.png",
    "Furnace": "cards/furnace.png",
    "Goblin Cage": "cards/goblin_cage.png",
    "Goblin Drill": "cards/goblin_drill.png",
    "Fireball": "cards/fireball.png",
    "Arrows": "cards/arrows.png",
    "Rage": "cards/rage.png",
    "Rocket": "cards/rocket.png",
    "Goblin Barrel": "cards/goblin_barrel.png",
    "Freeze": "cards/freeze.png",
    "Mirror": "cards/mirror.png",
    "Lightning": "cards/lightning.png",
    "Zap": "cards/zap.png",
    "Poison": "cards/poison.png",
    "Graveyard": "cards/graveyard.png",
    "The Log": "cards/the_log.png",
    "Tornado": "cards/tornado.png",
    "Clone": "cards/clone.png",
    "Earthquake": "cards/earthquake.png",
    "Barbarian Barrel": "cards/barbarian_barrel.png",
    "Heal Spirit": "cards/heal_spirit.png",
    "Giant Snowball": "cards/giant_snowball.png",
    "Royal Delivery": "cards/royal_delivery.png",
    "Void": "cards/void.png",
    "Goblin Curse": "cards/goblin_curse.png",
    "Spirit Empress": "cards/spirit_empress.png",
    "Vines": "cards/vines.png"
}

bot = Bot(token=API_TOKEN)
dp = Dispatcher()
r = redis.from_url(REDIS_URL, decode_responses=True)

# --- ЗАЩИТА ОТ ФЛУДА (УДАЛЕНИЕ) ---
delete_lock = asyncio.Semaphore(5)


async def safe_delete(message: Message):
    """Безопасное удаление сообщения с защитой от флуда и ошибок прав"""
    async with delete_lock:
        try:
            await message.delete()
            await asyncio.sleep(DELETE_INTERVAL)
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after)
            try:
                await message.delete()
            except Exception as e:
                logger.error(f"Ошибка после ожидания RetryAfter: {e}")
        except (TelegramBadRequest, TelegramForbiddenError) as e:
            logger.debug(f"Не удалось удалить {message.message_id} (уже удалено или нет прав): {e}")
        except Exception as e:
            logger.error(f"Критическая ошибка удаления: {e}")


# --- MIDDLEWARE: ТОЛЬКО ДЛЯ КОМАНД И КНОПОК ---
class ThrottlingMiddleware(BaseMiddleware):
    async def __call__(
            self,
            handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
            event: TelegramObject,
            data: Dict[str, Any]
    ) -> Any:
        if isinstance(event, Message):
            if not event.text or not event.text.startswith('/'):
                return await handler(event, data)

        user_id = event.from_user.id
        key = f"throttle:{user_id}"
        if await r.get(key):
            if isinstance(event, CallbackQuery):
                try:
                    await event.answer("⏳ Не спамьте кнопками!", show_alert=False)
                except Exception as e:
                    logger.error(f"Ошибка ответа на Callback при троттлинге: {e}")
            return

        await r.set(key, "1", ex=1)
        return await handler(event, data)


dp.callback_query.middleware(ThrottlingMiddleware())


# --- УТИЛИТЫ ---
def escape(text: str) -> str:
    return html.escape(str(text))


def get_user_link(user_id: int, name: str, is_host: bool = False) -> str:
    role = " 👑" if is_host else ""
    return f'<a href="tg://user?id={user_id}">{escape(name)}</a>{role}'


async def save_game(chat_id: int, data: dict):
    try:
        await r.set(f"game:{chat_id}", json.dumps(data), ex=86400)
        await r.sadd("active_games_list", chat_id)
    except Exception as e:
        logger.error(f"Ошибка сохранения игры в Redis (Chat: {chat_id}): {e}")


async def get_game(chat_id: int) -> Optional[dict]:
    try:
        data = await r.get(f"game:{chat_id}")
        return json.loads(data) if data else None
    except Exception as e:
        logger.error(f"Ошибка получения игры из Redis (Chat: {chat_id}): {e}")
        return None


async def delete_game(chat_id: int):
    try:
        await r.delete(f"game:{chat_id}")
        await r.srem("active_games_list", chat_id)
    except Exception as e:
        logger.error(f"Ошибка удаления игры из Redis (Chat: {chat_id}): {e}")


# --- КЛАВИАТУРЫ ---
def get_join_kb(game: dict):
    builder = InlineKeyboardBuilder()
    builder.button(text="🤺 Вступить в битву", callback_data="join_game")
    if len(game['players']) >= 3:
        builder.button(text="🚀 Запустить (👑)", callback_data="start_confirmed")
    builder.adjust(1)
    return builder.as_markup()


def get_voting_kb(game: dict):
    builder = InlineKeyboardBuilder()
    for i, (p_id, p_name) in enumerate(game['players'].items(), 1):
        builder.button(text=f"{i}. {escape(p_name)}", callback_data=f"v_{p_id}")
    voted_list = list(game['votes'].values())
    extra_votes = voted_list.count("extra_round")
    builder.button(text=f"🔄 Еще круг ({extra_votes})", callback_data="v_extra_round")
    builder.adjust(2)
    return builder.as_markup()


def generate_voting_text(game: dict) -> str:
    voted_list = list(game['votes'].values())
    total = len(game['players'])
    req = (total // 2) + 1
    text = f"🗳 <b>ВРЕМЯ ГОЛОСОВАНИЯ!</b> {TIME_VOTING} сек.\nПорог для изгнания: <b>{req}</b> голосов.\n\n🕵️ Кто шпион?\n\n"
    for i, (p_id, p_name) in enumerate(game['players'].items(), 1):
        count = voted_list.count(str(p_id))
        v_str = f" — <b>({count})</b>" if count > 0 else ""
        text += f"{i}. {escape(p_name)}{v_str}\n"
    return text


# --- ЛОГИКА ИГРЫ ---

async def run_turns(chat_id: int, reset_active: bool = True):
    game = await get_game(chat_id)
    if not game: return

    logger.info(f"[{chat_id}] Стадия ходов. Сброс: {reset_active}")
    game['stage'] = 'turns'
    if reset_active: game['active_player'] = None
    await save_game(chat_id, game)

    players_ids = list(game['players'].keys())
    start_from = 0
    if game.get('active_player'):
        try:
            start_from = players_ids.index(str(game['active_player']))
        except Exception as e:
            logger.error(f"Ошибка определения индекса активного игрока: {e}")
            start_from = 0

    for i in range(start_from, len(players_ids)):
        p_id = players_ids[i]
        game = await get_game(chat_id)
        if not game or game.get('stage') != 'turns': return

        game['active_player'] = int(p_id)
        game['first_msg_received'] = False

        try:
            msg = await bot.send_message(
                chat_id,
                f"🎤 <b>Ход:</b> {get_user_link(int(p_id), game['players'][p_id])}\n"
                f"⏳ <i>Остальные ждут.</i>\n"
                f"⚠️ <i>Время ожидания: <b>{TIME_FIRST_MSG}</b> сек.</i>",
                parse_mode="HTML")
            game['current_msg_id'] = msg.message_id
            await save_game(chat_id, game)
        except Exception as e:
            logger.error(f"[{chat_id}] Ошибка отправки сообщения хода игроку {p_id}: {e}")
            continue

        start_t = time.time()
        responded = False
        while time.time() - start_t < TIME_FIRST_MSG:
            g = await get_game(chat_id)
            if not g or g.get('first_msg_received'): responded = True; break
            await asyncio.sleep(0.5)

        if responded:
            try:
                # Включаем режим обсуждения в базе
                await bot.edit_message_text(chat_id=chat_id, message_id=msg.message_id,
                                            text=f"🎤 <b>Ход:</b> {get_user_link(int(p_id), game['players'][p_id])}\n📢 <b>Обсуждение началось!</b> {TIME_DISCUSSION} сек.",
                                            parse_mode="HTML")
            except Exception as e:
                logger.error(f"Ошибка редактирования сообщения в начале обсуждения: {e}")
            await asyncio.sleep(TIME_DISCUSSION)
        else:
            try:
                await bot.edit_message_text(chat_id=chat_id, message_id=msg.message_id,
                                            text=f"🎤 <b>Ход:</b> {get_user_link(int(p_id), game['players'][p_id])}\n⚠️ <i>Игрок промолчал.</i>",
                                            parse_mode="HTML")
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Ошибка редактирования сообщения (игрок промолчал): {e}")

    await start_voting(chat_id)


async def start_voting(chat_id: int):
    game = await get_game(chat_id)
    if not game: return

    logger.info(f"[{chat_id}] Начало голосования.")
    game.update({"stage": "voting", "active_player": None, "votes": {}})
    await save_game(chat_id, game)

    try:
        v_msg = await bot.send_message(chat_id, generate_voting_text(game), reply_markup=get_voting_kb(game),
                                       parse_mode="HTML")
        game['current_msg_id'] = v_msg.message_id
        await save_game(chat_id, game)
    except Exception as e:
        logger.error(f"[{chat_id}] Ошибка старта сообщения голосования: {e}")

    await asyncio.sleep(TIME_VOTING)
    game = await get_game(chat_id)
    if game and game.get('stage') == 'voting':
        await finish_round(chat_id)


async def finish_round(chat_id: int):
    game = await get_game(chat_id)
    if not game: return

    voted_list = list(game['votes'].values())
    total = len(game['players'])
    req = (total // 2) + 1

    if voted_list.count("extra_round") >= req or not any(v != "extra_round" for v in voted_list):
        try:
            await bot.send_message(chat_id, "🔄 <b>Большинство выбрало доп. круг!</b>", parse_mode="HTML")
        except Exception as e:
            logger.error(f"Ошибка отправки сообщения о доп. круге: {e}")
        await run_turns(chat_id, reset_active=True)
        return

    p_votes = [v for v in voted_list if v != "extra_round"]
    count_map = {pid: p_votes.count(pid) for pid in game['players'].keys()}
    sorted_res = sorted(count_map.items(), key=lambda x: x[1], reverse=True)

    if sorted_res and sorted_res[0][1] >= req:
        wid = sorted_res[0][0]
        logger.info(f"[{chat_id}] Изгнан {wid}.")
        try:
            photo = FSInputFile(CARDS.get(game['secret_card']))
            if int(wid) == game['spy_id']:
                await bot.send_photo(chat_id, photo=photo,
                                     caption=f"🎉 <b>ПОБЕДА ВОИНОВ!</b>\nШпион <b>{get_user_link(int(wid), game['players'][wid])}</b> разоблачен!\nКарта: {game['secret_card']}",
                                     parse_mode="HTML")
            else:
                await bot.send_photo(chat_id, photo=photo,
                                     caption=f"🕵️ <b>ШПИОН ПОБЕДИЛ!</b>\nНастоящий шпион: {get_user_link(game['spy_id'], game['players'][str(game['spy_id'])])}\nКарта: {game['secret_card']}",
                                     parse_mode="HTML")
        except Exception as e:
            logger.error(f"[{chat_id}] Ошибка финала (отправка фото/текста): {e}")
        await delete_game(chat_id)
    else:
        try:
            await bot.send_message(chat_id, "⚖️ <b>Нет большинства.</b> Новый круг!", parse_mode="HTML")
        except Exception as e:
            logger.error(f"Ошибка отправки сообщения об отсутствии большинства: {e}")
        await run_turns(chat_id, reset_active=True)


# --- ОБРАБОТЧИКИ ---

@dp.message(Command("startgame"))
async def cmd_start(message: Message):
    if message.chat.type == "private":
        return await message.answer(
            "❌ <b>Битва невозможна!</b>\n\n"
            "Игру «Шпион» можно запустить только в <b>групповом чате</b>, "
            "где есть хотя бы 3 участника.\n\n"
            "Добавь меня в группу, сделай админом и попробуй снова! 🏰",
            parse_mode="HTML"
        )

    if await get_game(message.chat.id): return
    game_data = {
        "chat_id": message.chat.id, "creator_id": message.from_user.id, "is_started": False,
        "players": {str(message.from_user.id): message.from_user.full_name},
        "spy_id": None, "secret_card": None, "active_player": None, "stage": "lobby",
        "first_msg_received": False, "votes": {}, "current_msg_id": None
    }
    await save_game(message.chat.id, game_data)
    try:
        await message.answer(
            f"🏰 <b>АРЕНА</b>\nКороль: {get_user_link(message.from_user.id, message.from_user.full_name, True)}\n\n"
            f"Убедись, что запустил бота!\n"
            f"👉 @{(await bot.get_me()).username}",
            reply_markup=get_join_kb(game_data), parse_mode="HTML")
    except Exception as e:
        logger.error(f"Ошибка при создании игры (сообщение): {e}")


@dp.callback_query(F.data == "join_game")
async def join_callback(callback: CallbackQuery):
    game = await get_game(callback.message.chat.id)
    if not game or game['is_started']:
        try:
            return await callback.answer("⚠️ Игра уже идет!")
        except Exception as e:
            logger.error(f"Ошибка ответа на Callback join_game: {e}")
            return

    uid = str(callback.from_user.id)
    if uid in game['players']:
        try:
            return await callback.answer("✅ Ты уже в игре!")
        except Exception as e:
            logger.error(f"Ошибка ответа на Callback (уже в игре): {e}")
            return

    game['players'][uid] = callback.from_user.full_name
    await save_game(callback.message.chat.id, game)

    if len(game['players']) == 3:
        async def autostart(cid):
            await asyncio.sleep(TIME_AUTOSTART)
            g = await get_game(cid)
            if g and not g['is_started'] and len(g['players']) >= 3:
                await start_game_logic(cid)

        asyncio.create_task(autostart(callback.message.chat.id))

    plist = "\n".join(
        [f"🔹 {get_user_link(int(p), n, int(p) == game['creator_id'])}" for p, n in game['players'].items()])
    try:
        await callback.message.edit_text(
            f"🏰 <b>ВОИНЫ:</b>\n{plist}" +
            (f"\n\n⏰ Автостарт через <b>{TIME_AUTOSTART}</b> сек.\n\n" if len(game['players']) >= 3 else "\n\n") +
            f"Убедись, что запустил бота!\n"
            f"👉 @{(await bot.get_me()).username}",
            reply_markup=get_join_kb(game),
            parse_mode="HTML"
        )
        await callback.answer("⚔️ Ты вступил!")
    except Exception as e:
        logger.error(f"Ошибка обновления лобби после вступления: {e}")


@dp.message(Command("stopgame"))
async def cmd_stop(message: Message):
    game = await get_game(message.chat.id)
    if not game: return
    try:
        member = await message.chat.get_member(message.from_user.id)
        if member.status in ["creator", "administrator"]:
            await delete_game(message.chat.id)
            await message.answer("🛑 Игра принудительно остановлена.")
    except Exception as e:
        logger.error(f"Ошибка при остановке игры: {e}")


@dp.callback_query(F.data == "start_confirmed")
async def manual_start(callback: CallbackQuery):
    game = await get_game(callback.message.chat.id)
    if not game or game['is_started']: return
    if callback.from_user.id != game['creator_id']:
        try:
            return await callback.answer("👑 Запустить игру может только хост!", show_alert=True)
        except Exception as e:
            logger.error(f"Ошибка ответа хосту: {e}")
            return

    await start_game_logic(callback.message.chat.id)
    try:
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка закрытия callback start_confirmed: {e}")


async def check_user_started_bot(user_id: int) -> bool:
    try:
        await bot.send_chat_action(user_id, "typing")
        return True
    except (TelegramForbidden, TelegramBadRequest):
        return False
    except Exception as e:
        logger.error(f"Ошибка в check_user_started_bot для {user_id}: {e}")
        return False


async def check_bot_rights(chat_id: int) -> bool:
    try:
        bot_member = await bot.get_chat_member(chat_id, (await bot.get_me()).id)
        if isinstance(bot_member, (types.ChatMemberAdministrator, types.ChatMemberOwner)):
            return bot_member.can_delete_messages
        return False
    except Exception as e:
        logger.error(f"Ошибка при проверке прав бота в чате {chat_id}: {e}")
        return False


async def start_game_logic(chat_id: int):
    game = await get_game(chat_id)
    if not game or game['is_started']: return

    if not await check_bot_rights(chat_id):
        try:
            bot_info = await bot.get_me()
            return await bot.send_message(
                chat_id,
                f"❌ <b>Ошибка!</b>\nСделайте бота администратором с правом <b>удаления сообщений</b>. @{bot_info.username}",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Ошибка сообщения о правах: {e}")
            return

    valid_ids = []
    inactive_users = []

    for p_id in game['players'].keys():
        if await check_user_started_bot(int(p_id)):
            valid_ids.append(p_id)
        else:
            inactive_users.append(get_user_link(int(p_id), game['players'][p_id]))

    if inactive_users:
        inactive_list = "\n".join([f"🔴 {user}" for user in inactive_users])
        try:
            bot_info = await bot.get_me()
            await bot.send_message(
                chat_id,
                f"⚠️ <b>Игра не может начаться!</b>\n"
                f"<b>Все</b> участники должны активировать бота в ЛС.\n\n"
                f"<b>Не активировали игру:</b>\n{inactive_list}\n\n"
                f"Игрокам нужно нажать /start в @{bot_info.username}\n\n"
                f"Остановить игру: /stopgame",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Ошибка сообщения о неактивных пользователях: {e}")
        return

    if len(valid_ids) < 3:
        try:
            await bot.send_message(chat_id, "⚠️ Для битвы нужно минимум 3 игрока!")
        except Exception as e:
            logger.error(f"Ошибка сообщения о кол-ве игроков: {e}")
        return

    game.update({
        "is_started": True,
        "spy_id": int(random.choice(valid_ids)),
        "secret_card": random.choice(list(CARDS.keys())),
        "stage": "turns"
    })
    await save_game(chat_id, game)

    tasks = []
    for pid in valid_ids:
        if int(pid) == game['spy_id']:
            tasks.append(bot.send_message(int(pid), "🕵️ <b>ТЫ ШПИОН!</b>", parse_mode="HTML"))
        else:
            tasks.append(bot.send_photo(
                int(pid),
                photo=FSInputFile(CARDS[game['secret_card']]),
                caption=f"🃏 Карта: {game['secret_card']}"
            ))

    await asyncio.gather(*tasks, return_exceptions=True)
    try:
        await bot.send_message(chat_id, "🎯 <b>Битва началась!</b> Роли разосланы.", parse_mode="HTML")
    except Exception as e:
        logger.error(f"Ошибка финального сообщения о старте: {e}")
    asyncio.create_task(run_turns(chat_id, reset_active=True))


@dp.callback_query(F.data.startswith("v_"))
async def vote_callback(callback: CallbackQuery):
    game = await get_game(callback.message.chat.id)
    if not game or game.get('stage') != 'voting':
        try:
            return await callback.answer("⏳ Не время!")
        except Exception as e:
            logger.error(f"Ошибка ответа голосования: {e}")
            return

    if str(callback.from_user.id) not in game['players']:
        try:
            return await callback.answer("❌ Ты не в игре!", show_alert=True)
        except Exception as e:
            logger.error(f"Ошибка ответа не игроку: {e}")
            return

    target = callback.data.split("_", 1)[1]
    if str(callback.from_user.id) == target:
        try:
            return await callback.answer("🚫 За себя нельзя!", show_alert=True)
        except Exception as e:
            logger.error(f"Ошибка ответа при голосе за себя: {e}")
            return

    game['votes'][str(callback.from_user.id)] = target
    await save_game(callback.message.chat.id, game)
    try:
        await callback.answer("🎯 Голос принят!")
        await callback.message.edit_text(generate_voting_text(game), reply_markup=get_voting_kb(game),
                                         parse_mode="HTML")
    except Exception as e:
        logger.error(f"Ошибка обновления текста голосования: {e}")


@dp.message(Command("start"), F.chat.type == "private")
async def cmd_start_private(message: Message):
    bot_info = await bot.get_me()
    # Замени ссылку ниже на реальную ссылку своего чата
    group_link = "https://t.me/arena_clashroyale"

    text = (
        f"👋 <b>Привет, Воин Арены!</b>\n\n"
        f"Я — бот для игры в <b>Шпиона</b> в стиле Clash Royale.\n"
        f"✅ <b>Ты успешно активировал меня!</b>\n"
        f"Теперь я смогу присылать тебе твои секретные роли и карты. 🃏\n\n"
        f"🏰 <b>Где играть? У тебя есть два варианта:</b>\n\n"
        f"1️⃣ <b>Общая Арена (наш чат):</b>\n"
        f"Заходи к нам, здесь всегда есть с кем собрать партию и потестить новые стратегии. "
        f"Знакомься, общайся и вычисляй шпионов в режиме нон-стоп!\n"
        f"👉 <a href='{group_link}'>ВСТУПИТЬ В ОБЩИЙ ЧАТ</a>\n\n"
        f"2️⃣ <b>Твоя личная Арена:</b>\n"
        f"Хочешь играть только со своими друзьями? Без проблем!\n"
        f"• Просто <b>добавь бота</b> в свою группу.\n"
        f"• Сделай его <b>админом</b> (обязательно право «Удаление сообщений»).\n"
        f"• Напиши <code>/startgame</code> и начинай битву!\n"
        f"👉 <b>Бот:</b> @{bot_info.username}\n\n"
        f"📌 <b>Команды:</b>\n"
        f"/info — правила игры и описание\n"
        f"/help — список всех команд"
    )

    await message.answer(text, parse_mode="HTML", disable_web_page_preview=True)


@dp.message(Command("info"))
async def cmd_info(message: Message):
    # Замени на ссылку на свой канал или пост с правилами
    info_channel_link = "https://t.me/spy_clashroyale"

    text = (
        "🕵️ <b>Об игре «Шпион: Clash Royale»</b>\n\n"
        "Это игра на логику и блеф. Все игроки знают секретную карту, кроме одного — <b>Шпиона</b>.\n\n"
        "🔹 <b>Цель Воинов:</b> вычислить шпиона, задавая наводящие вопросы.\n"
        "🔹 <b>Цель Шпиона:</b> не выдать себя и угадать карту по разговорам.\n\n"
        "🎮 <b>Краткий процесс:</b>\n"
        "1. Игроки ходят по очереди.\n"
        "2. У активного игрока есть 25 секунд на первое слово.\n"
        "3. После этого чат открыт 25 секунд для всех.\n"
        "4. В конце — голосование за изгнание шпиона.\n\n"
        "📖 <b>Нужно больше подробностей?</b>\n"
        "Подробные правила, описание всех карт, новости обновлений и гайды ты найдешь в нашем официальном канале:\n"
        f"👉 <a href='{info_channel_link}'>БАЗА ЗНАНИЙ АРЕНЫ</a>\n\n"
        "<i>Следи за новостями, чтобы не пропустить новые карты и режимы!</i>"
    )

    await message.answer(text, parse_mode="HTML", disable_web_page_preview=True)

@dp.message(Command("help"))
async def cmd_help(message: Message):
    text = (
        "🛠 <b>Список команд бота:</b>\n\n"
        "<b>В группе:</b>\n"
        "/startgame — Начать новую игру\n"
        "/stopgame — Остановить игру (только админы)\n"
        "/info — Правила игры\n"
        "/help — Показать это сообщение\n\n"
        "<b>В личных сообщениях:</b>\n"
        "/start — Активировать бота для получения ролей"
    )
    await message.answer(text, parse_mode="HTML")


@dp.message()
async def filter_messages(message: Message):
    game = await get_game(message.chat.id)
    if not game or not game['is_started'] or game.get('stage') != 'turns': return

    if message.from_user.id == game['active_player'] and not game['first_msg_received']:
        game['first_msg_received'] = True
        await save_game(message.chat.id, game)
    elif message.from_user.id != game['active_player'] and not game['first_msg_received']:
        # Если пишет не тот, чей ход, и обсуждение еще не началось — удаляем
        asyncio.create_task(safe_delete(message))


async def main():
    # Установка подсказок команд (синяя кнопка "Menu")
    commands = [
        types.BotCommand(command="startgame", description="Начать игру"),
        types.BotCommand(command="stopgame", description="Остановить игру"),
        types.BotCommand(command="info", description="Как играть?"),
        types.BotCommand(command="help", description="Список команд"),
    ]
    await bot.set_my_commands(commands)

    logger.info("Бот запущен. Очередь удаления активна.")
    try:
        chats = await r.smembers("active_games_list")
        for cid in chats:
            g = await get_game(int(cid))
            if g and g['is_started']:
                stage = g.get('stage', 'turns')
                if stage == 'voting':
                    asyncio.create_task(start_voting(int(cid)))
                else:
                    asyncio.create_task(run_turns(int(cid), reset_active=False))
    except Exception as e:
        logger.error(f"Ошибка восстановления игр при старте: {e}")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())