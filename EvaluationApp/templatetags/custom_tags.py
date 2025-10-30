from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    return dictionary.get(str(key), "")


@register.filter
def index(sequence, position):
    try:
        return sequence[int(position)]
    except:
        return None


@register.filter
def split(value, delimiter=","):
    return value.split(delimiter)


@register.filter(name='add_class')
def add_class(field, css_class):
    return field.as_widget(attrs={"class": css_class})
