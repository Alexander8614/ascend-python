# from pathlib import Path

# VALUES = [
#     'Bridal look, start to finish',
#     45000,
#     20875.0,
#     ['glam', 'tutorial', 'bridal'],
#     {'title': 'Client transformation', 'views': 45000},
#     Path('data'),
#     None,
# ]



# # for value in VALUES:
# #     names_in_dir_list = dir(value)
# #     short_dir_list = []
# #     for name in names_in_dir_list:
# #         if not name.startswith('_'):
# #             short_dir_list.append(name)
# #     print(f'{str(type(value)):<38}{len(short_dir_list):>4}  {short_dir_list[0:4]}')      

# # for value in VALUES:
# #     print(f'{str(type(value)):<38}{str(hasattr(value,'lower'))}')


# # title = 'Bridal look, start to finish'

# # print(title.upper)
# # print(title.upper())
# # print(bool(title.upper))


# tags = ['tutorial', 'glam', 'bridal']

# print(sorted(tags))
# print(tags)
# result = tags.sort()
# print(result)
# print(tags)

iso ='PT1H2M30S'
hours = 0
minutes = 0
seconds = 0

if iso.find('H') > 0:
    hours = iso[2: iso.find('H')]
if iso.find('M') > 0 and iso.find('H') > 0:
    minutes = iso[iso.find('H') + 1 : iso.find('M')]
if iso.find ('M') > 0 and  iso.find('H') < 0:
    minutes = iso[2 : iso.find('M')]
if iso.find('S') > 0 and iso.find('M') > 0:  # H existe o no y M exiten 
    seconds = iso[iso.find('M') + 1 : iso.find('S')]
if iso.find('S') > 0 and iso.find('H') > 0 and iso.find('M') < 0:  # H exite M no
    seconds = iso[iso.find('H') + 1 : iso.find('S')]
if iso.find('S') > 0 and iso.find('H') < 0 and iso.find('M') < 0: # H no exite M no existe
    seconds = iso[2: iso.find('S')]


print(hours)
print(minutes)
print(seconds)


