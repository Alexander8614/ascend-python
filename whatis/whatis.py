from pathlib import Path

VALUES = [
    'Bridal look, start to finish',
    45000,
    20875.0,
    ['glam', 'tutorial', 'bridal'],
    {'title': 'Client transformation', 'views': 45000},
    Path('data'),
    None,
]



for value in VALUES:
    names_in_dir_list = dir(value)
    short_dir_list = []
    for name in names_in_dir_list:
        if not name.startswith('_'):
            short_dir_list.append(name)
    print(f'{str(type(value)):<38}{len(short_dir_list):>4}  {short_dir_list[0:4]}')      

for value in VALUES:
    print(f'{str(type(value)):<38}{str(hasattr(value,'lower'))}')


