import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
import random
import os
from dotenv import load_dotenv
load_dotenv()
TOKEN = os.getenv("VK_TOKEN")
vk_session=vk_api.VkApi(token=TOKEN)
longpoll=VkLongPoll(vk_session)
vk=vk_session.get_api()
user_states = {}
print('бот запущен и готов отвечать')
def send_message(user_id, text, keyboard=None):
    vk.messages.send(
        user_id=user_id,
        message=text,
        random_id=random.randint(1, 2**31),
        keyboard=keyboard
    )
def load_words():
        with open("words.txt", "r", encoding="utf-8") as f:
         return [line.strip() for line in f if line.strip()]
WORDS = load_words()
print("Загружено слов:", len(WORDS))
print("Первое слово:", WORDS[0])
print("Последнее слово:", WORDS[-1])
def main_keyboard():
    keyboard=VkKeyboard(one_time=False)
    keyboard.add_button('Повторение', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('Меню', color=VkKeyboardColor.SECONDARY)
    keyboard.add_button('Тренажер заданий типа ЕГЭ',color=VkKeyboardColor.POSITIVE)
    return keyboard.get_keyboard()
def trainer_keyboard(word_lower):
    keyboard = VkKeyboard(inline=True)
    vowels = "аеёиоуыэюя"
    count = 0
    for i, n in enumerate(word_lower):
        if n in vowels:
            if count == 5:
                keyboard.add_line()
                count = 0
            keyboard.add_button(f"{n}:{i}", color=VkKeyboardColor.PRIMARY)
            count += 1
    return keyboard.get_keyboard()
def start_word(user_id):
    word = random.choice(WORDS)
    word_lower = word.lower()
    correct= None
    for i, n in enumerate(word):
        if n.isupper():
            correct= i
            break
    user_states[user_id] = {"word": word, "answer": correct}
    send_message(
        user_id,
        f"Поставь ударение в слове:\n\n{word_lower}",
        trainer_keyboard(word_lower)
    )
def correct_pose(word):
    for i, n in enumerate(word):
        if n.isupper():
            return i
    return None
def wrong(word_lower, correct_pos):
    vowels = "аеёиоуыэюя"
    other_vowels=[i for i, ch in enumerate(word_lower) if ch in vowels and i!=correct_pos]
    if not other_vowels:
        return None
    wrong_pos=random.choice(other_vowels)
    result=""
    for i, ch in enumerate(word_lower):
        if i==wrong_pos:
            result+=ch.upper()
        else:
            result+=ch
    return result
def fipi(user_id):
    sample=random.sample(WORDS,min(5, len(WORDS)))
    items=[]
    for word in sample:
        correct_pos=correct_pose(word)
        word_lower=word.lower()
        if random.random()<0.5:
            items.append((word,True))
        else:
            wrong_n=wrong(word_lower,correct_pos)
            if wrong_n is None:
                items.append((word,True))
            else:
                items.append((wrong_n,False))
    lines=["Укажите варианты ответов, в которых ВЕРНО выделена буква, обозначающая ударный гласный звук.\n",
           "Запишите номера ответов слитно без пробелов и запятых.\n"]
    for i, (w,_) in enumerate(items, start=1):
        lines.append(f"{i}){w}")
    text="\n".join(lines)
    correct_numb=[i for i, (_,is_corr) in enumerate(items, start=1) if is_corr]
    user_states[user_id]={
        "mode":"fipi_rep",
        "correct_numb":correct_numb,
        "items":items
    }
    send_message(user_id, text,main_keyboard())
for event in longpoll.listen():
    if event.type == VkEventType.MESSAGE_NEW and event.to_me:
        request = event.text.lower().strip()
        user_id = event.user_id
        if request == "меню" or request == "начать":
            user_states.pop(user_id, None)
            send_message(
                user_id,
                "Привет! Это бот-тренажёр ударений из ЕГЭ по русскому.\n" 
                "Все слова взяты с сайта ФИПИ.\n\n"
                "Нажми «Тренажёр заданий типа ЕГЭ» или «Повторение», чтобы начать.",
                main_keyboard()
            )
            continue
        if request == "повторение":
            user_states.pop(user_id,None)
            send_message(user_id, "Поехали!", main_keyboard())
            start_word(user_id)
            continue
        if request == "тренажер заданий типа егэ":
            user_states.pop(user_id,None)
            fipi(user_id)
            continue 
        if user_id in user_states and user_states[user_id].get("mode")=="fipi_rep":
            state=user_states[user_id]
            correct_numb=state["correct_numb"]
            user_numb=[int(ch) for ch in request if ch.isdigit()]
            if not user_numb:
                send_message(user_id, 'Напиши хотя бы один номер', main_keyboard())
                continue
            if set(user_numb)==set(correct_numb):
                send_message(
                    user_id,
                    f'Верно! Правильные номера: {correct_numb}.',
                    main_keyboard()
                )
            else:
                send_message(
                    user_id,
                    f'Не совсем.\nПравильные номера: {correct_numb}.\n'
                    f'Ты выбрал: {user_numb}.',
                    main_keyboard()
                )
            user_states.pop(user_id, None)
            fipi(user_id)
            continue
        if user_id in user_states:
            state = user_states[user_id]
            correct = state["answer"]
            word = state["word"]
            word_lower=word.lower()
            correct_n=word_lower[correct]
            if request == f"{correct_n}:{correct}":
                send_message(
                    user_id,
                    f"Верно! Ударение на «{correct_n}:{correct}».\n\nМолодец!",
                    main_keyboard()
                )
                start_word(user_id)
            else:
                send_message(
                    user_id,
                    f"Неправильно.\nПравильно: {word.lower()} — ударение на «{correct_n}:{correct}».",
                    main_keyboard()
                )
                start_word(user_id)
            continue
        send_message(
            user_id,
            "Я тебя не понял. Нажми «Тренажёр заданий типа ЕГЭ», «Повторение» или «Меню».",
            main_keyboard()
        )   
