"""Перевірка інтерфейсу на чистій демонстраційній БД. Створює читача і бронювання."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,sys
APP=Path(__file__).resolve().parents[1]
base=sys.argv[1].rstrip('/') if len(sys.argv)>1 else 'http://127.0.0.1:8080'
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1000},locale='uk-UA')
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base);page.get_by_role('heading',name='Вітаємо в книго',exact=False).wait_for(timeout=20000)
    pages=['dashboard']
    for route in ['catalogue','reservations','loans','readers','fund','notifications','analytics','audit','help']:
        page.goto(base+'/#'+route);page.locator('h1').wait_for();page.wait_for_timeout(150)
        assert page.locator('h1').inner_text()!='',route
        assert page.locator('.loading').count()==0,route
        assert 'Не вдалося завантажити' not in page.locator('main').inner_text(),route
        pages.append(route)
    page.goto(base+'/#catalogue');page.locator('#search-input').fill('Моделювання');assert page.locator('.book-card').count()==2;page.locator('#search-input').fill('Моделювання програмних');assert page.locator('.book-card').count()==1
    page.locator('#search-input').fill('НЕІСНУЮЧЕВИДАННЯ');page.get_by_role('heading',name='Нічого не знайдено').wait_for();page.get_by_role('button',name='Скинути фільтри').click();assert page.locator('.book-card').count()==9
    page.locator('[data-act=book-info]').first.click();assert page.locator('dialog[open]').count()==1;page.get_by_role('button',name='Закрити',exact=True).last.click()
    page.goto(base+'/#readers');page.get_by_role('button',name='Додати читача',exact=True).click();page.get_by_label('Повне ім’я').fill('Інтерфейс Тест');page.get_by_label('Електронна адреса').fill('ui@demo.university.example');page.locator('dialog button[type=submit]').click();page.wait_for_selector('dialog[open]',state='detached');page.locator('#search-input').fill('Інтерфейс Тест');page.get_by_text('ui@demo.university.example',exact=True).wait_for()
    with page.expect_download() as download:page.get_by_role('button',name='Експорт CSV').click()
    assert download.value.suggested_filename=='library-readers.csv'
    page.locator('#role-select').select_option('READER')
    page.get_by_role('heading',name='Каталог видань',exact=True).wait_for()
    page.locator('[href="#dashboard"]').first.click()
    page.get_by_role('heading',name='Моя бібліотека',exact=True).wait_for()
    assert not page.locator('[href="#readers"]').count()
    page.locator('[href="#catalogue"]').first.click()
    page.locator('[data-act=reserve]:enabled').first.click()
    page.locator('dialog button[type=submit]').click()
    page.get_by_text('Бронювання створено.',exact=False).first.wait_for(timeout=5000)
    page.locator('[href="#dashboard"]').first.click()
    page.get_by_text('2 / 3',exact=True).wait_for(timeout=5000)
    page.locator('#role-select').select_option('VISITOR');page.get_by_role('heading',name='Каталог видань',exact=True).wait_for();assert page.locator('[data-act=reserve]:enabled').count()==0
    page.locator('#role-select').select_option('ADMINISTRATOR');page.get_by_role('heading',name='Каталог видань',exact=True).wait_for()
    page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(150);assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1')
    assert not errors,errors
    (APP/'evidence').mkdir(exist_ok=True)
    (APP/'evidence/lab11_browser_checks.json').write_text(json.dumps({'status':'PASS','pages':pages,'checks':['10 pages loaded','catalogue search','empty state and reset','book detail dialog','reader form persists','CSV download','reader personal dashboard and reservation','visitor role controls','390px layout','no unhandled JavaScript errors'],'unhandled_errors':errors},ensure_ascii=False,indent=2)+'\n')
    browser.close()
