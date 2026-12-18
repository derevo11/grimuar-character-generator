"""Векторные аватары: локальная графика без внешних изображений."""
def draw(canvas, race, cls):
    canvas.delete('all')
    skin={'Человек':'#c99876','Эльф':'#e2c6a1','Дварф':'#b98265','Полурослик':'#d6a77f','Орк':'#78916c'}[race]
    accent={'Воин':'#a85d55','Маг':'#8978b8','Плут':'#6d8791','Жрец':'#d8b46b','Следопыт':'#729573','Бард':'#b879a2'}[cls]
    c=canvas
    c.create_oval(5,5,111,111,fill='#202839',outline='#a68b59',width=2)
    c.create_oval(14,14,102,102,outline='#485166')
    c.create_polygon(21,101,28,79,44,69,72,69,88,79,95,101,fill=accent,outline='#101722',width=2)
    c.create_polygon(47,68,58,87,69,68,fill=skin,outline='#101722')
    if race in ('Эльф','Орк'):
        c.create_polygon(42,44,22,32,32,57,43,61,fill=skin,outline='#101722');c.create_polygon(74,44,94,32,84,57,73,61,fill=skin,outline='#101722')
    else:
        c.create_oval(32,43,47,63,fill=skin,outline='#101722');c.create_oval(69,43,84,63,fill=skin,outline='#101722')
    c.create_polygon(37,34,46,24,70,24,79,34,77,59,68,73,48,73,39,59,fill=skin,outline='#101722',width=2)
    c.create_polygon(35,42,33,30,43,19,66,16,80,27,82,43,70,32,55,35,46,29,fill='#40323c',outline='#101722')
    for x in (48,68):c.create_line(x-4,47,x+4,47,fill='#292333',width=2)
    c.create_line(58,48,55,57,60,57,fill='#795b50',width=1)
    c.create_line(52,63,64,63,fill='#563b36',width=2)
    if race=='Дварф':c.create_polygon(40,56,48,60,58,65,68,60,76,56,73,75,58,88,43,75,fill='#67443b',outline='#30262c')
    if race=='Орк':
        for x in (49,67):c.create_polygon(x-3,65,x,56,x+3,65,fill='#f3e4c4',outline='#776b55')
    if cls=='Маг':c.create_polygon(29,35,48,32,65,8,79,32,91,36,83,42,34,42,fill=accent,outline='#d7bd85',width=1)
    elif cls=='Воин':c.create_polygon(34,39,34,25,46,15,70,15,82,25,82,39,70,35,58,29,46,35,fill='#8f9ca8',outline='#d4c4a4')
    elif cls in ('Плут','Следопыт'):c.create_arc(28,13,88,83,start=0,extent=180,style='arc',outline=accent,width=8)
    elif cls=='Жрец':c.create_rectangle(53,78,63,94,fill='#f0d99c',outline='');c.create_rectangle(48,82,68,87,fill='#f0d99c',outline='')
    elif cls=='Бард':c.create_polygon(74,27,89,10,87,30,78,38,fill=accent,outline='#e5bb72')
    c.create_oval(49,91,67,109,fill='#171b26',outline='#e5bb72');c.create_text(58,100,text=cls[0],fill='#e5bb72',font=('Segoe UI',9,'bold'))
