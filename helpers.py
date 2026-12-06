from datetime import datetime, date

def parse_date(liste, index):
    # Element [index] der Tupel in der Liste von Tupeln [liste] in Datum umwandeln und Ausgabe als Liste von Listen
    items = []
    for element in liste:
        element = list(element)
        if element[index] is not None:
            element[index] = datetime.strptime(element[index], "%Y-%m-%d").date()
        items.append(element)
    return items

def parse_bund(bund):
        if bund == "on":
            return 1
        else:
            return 0

def check_leer(input):
    if input == '' or input == 'None':
        return None
    else:
        return input

