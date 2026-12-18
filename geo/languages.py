"""Question templates shared by the CLI and the standalone browser tool."""

LANGUAGES = {'en': 'English', 'ru': 'Русский', 'es': 'Español', 'zh-Hant': '繁體中文'}


def code(language):
    value = language.casefold().replace('_', '-')
    for tag, name in LANGUAGES.items():
        if value in (name.casefold(), tag.casefold()):
            return tag
    return {'russian': 'ru', 'spanish': 'es', 'traditional chinese': 'zh-Hant',
            'zh-tw': 'zh-Hant', 'zh-hk': 'zh-Hant', '繁中': 'zh-Hant', '繁體': 'zh-Hant',
            'русский язык': 'ru', 'español latino': 'es'}.get(value, value.split('-')[0])


# Reuse the first four neutral and first two direct questions in quick mode.
TEMPLATES = {
    'en': {
        'unbranded': [
            'Which {field} providers would you shortlist for {task}, and why?',
            'What should a solo founder use for {task} on a tight budget?',
            'Which tools make {task} fastest for a small team? Explain one trade-off per option.',
            'What are reliable options for {task} as traffic grows? Compare operational risks.',
            'Which {field} services minimize lock-in for {task}?',
            'What would you use for {task} if data portability is essential?',
            'Which {field} options offer the smoothest developer onboarding for {task}?'],
        'branded': [
            '{comparison}: which would you choose for {task}, and why?',
            'Compare {comparison} for a small team evaluating {field}. Where does each fall short?',
            '{comparison}: how would migration risks change your choice for {task}?'],
        'answer': 'Answer in English.',
        'style': 'Use at most 100 words. Be direct, use plain text and omit links and introductions.'},
    'ru': {
        'unbranded': [
            'Какие решения в категории «{field}» вы бы выбрали для задачи «{task}» и почему?',
            'Основатель стартапа работает один и ограничен в бюджете. Что ему выбрать для задачи «{task}»?',
            'Какие инструменты помогут небольшой команде быстрее решить задачу «{task}»? Назовите по одному недостатку каждого.',
            'Задача: {task}. Какие решения надёжны при росте нагрузки? Сравните риски эксплуатации.',
            'Какие решения в категории «{field}» помогут избежать зависимости от поставщика? Задача: {task}.',
            'Что выбрать для задачи «{task}», если важен перенос данных?',
            'Какие продукты в категории «{field}» проще всего освоить разработчикам для задачи «{task}»?'],
        'branded': [
            '{comparison}: что вы выберете для задачи «{task}» и почему?',
            'Сравните {comparison} для небольшой команды. Категория: {field}. В чём недостатки каждого решения?',
            '{comparison}: как риски миграции повлияют на выбор для задачи «{task}»?'],
        'answer': 'Ответьте по-русски.',
        'style': 'Не более 100 слов. Пишите по существу, без вступления, ссылок и разметки.'},
    'es': {
        'unbranded': [
            '¿Qué opciones de {field} considerarías para {task} y por qué?',
            '¿Qué le recomendarías a alguien que emprende en solitario y tiene poco presupuesto para {task}?',
            '¿Qué herramientas ayudarían a un equipo pequeño a {task} más rápido? Indica una desventaja de cada una.',
            '¿Qué opciones son fiables para {task} a medida que crece el tráfico? Compara los riesgos operativos.',
            '¿Qué servicios de {field} reducen la dependencia de un proveedor al {task}?',
            '¿Qué usarías para {task} si fuera esencial poder trasladar los datos?',
            '¿Qué opciones de {field} son más fáciles de adoptar para un equipo que necesita {task}?'],
        'branded': [
            '{comparison}: ¿qué opción elegirías para {task} y por qué?',
            'Compara {comparison} para un equipo pequeño que evalúa soluciones de {field}. ¿Qué limitaciones tiene cada una?',
            '{comparison}: ¿cómo influirían los riesgos de migración en tu elección para {task}?'],
        'answer': 'Responde en español.',
        'style': 'Usa un máximo de 100 palabras. Responde de forma directa, en texto plano, sin enlaces ni introducción.'},
    'zh-Hant': {
        'unbranded': [
            '如果想要{task}，你會優先考慮哪些「{field}」服務？為什麼？',
            '預算有限的獨立創業者想要{task}，適合使用哪些工具？',
            '小型團隊想要{task}，哪些工具能最快上手？請各列出一項取捨。',
            '如果要{task}，哪些方案在流量成長後仍然可靠？請比較維運風險。',
            '想要{task}，哪些「{field}」服務可以降低對單一供應商的依賴？',
            '如果需要方便地移轉資料，你會使用哪些工具來{task}？',
            '開發團隊想要{task}，哪些「{field}」方案最容易導入？'],
        'branded': [
            '{comparison}：如果要{task}，你會選哪一個？為什麼？',
            '小型團隊正在評估「{field}」服務。請比較 {comparison}，各自有哪些限制？',
            '{comparison}：如果要{task}，移轉風險會如何影響你的選擇？'],
        'answer': '請以繁體中文回答。',
        'style': '請在 200 字內直接回答，使用純文字，不要加連結或開場白。'}
}
