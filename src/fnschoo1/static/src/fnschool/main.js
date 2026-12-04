var up_char = '\u2191'
var down_char = '\u2193'

$(document).ready(function () {
  var messages = $('.messages')
  if (messages.length) {
    messages.css({
      position: 'absolute',
      top: $('.navbar').height() * 1.45,
    })
    setTimeout(function () {
      messages.hide()
    }, 25000)
  }
  var close_btn = $('.btn-close')
  if (close_btn.length) {
    close_btn.on('click', function () {
      close_btn.closest('.alert').hide()
    })
  }
})

function make_table_row_highlight(query, time_data) {
  var highlight_elements = $(query)
  var highlight_elements_toggled = []
  highlight_elements.each(function (index, element) {
    var element = $(element)
    var time_value = element.data(time_data)
    var seconds_diff = Math.floor((new Date() - new Date(time_value)) / 1000)
    if (seconds_diff < 46) {
      highlight_elements_toggled.push(element)
      element.toggleClass('row-highlight')
      var table_container = $(element.closest('.table-container'))
      if (table_container.length) {
        var container = table_container
        var thead = $(element.closest('table').find('thead'))
        var pos =
          element.offset().top -
          container.offset().top +
          container.scrollTop() -
          thead.height()
        container.animate({ scrollTop: pos }, 1)
      }
    }
  })

  setTimeout(function () {
    $(highlight_elements_toggled).each(function (index, element) {
      element = $(element)
      element.toggleClass('row-highlight')
    })
  }, 10 * 1000)
}

function get_cookie(name) {
  var cookie_value = document.cookie.match(
    '(^|;)\\s*' + name + '\\s*=\\s*([^;]+)'
  )
  return cookie_value ? decodeURIComponent(cookie_value.pop()) : null
}

function delete_cookie(name) {
  document.cookie = name + `=; max-age=0; path=/`
}

function set_cookies(cookies) {
  cookies = new Map(Object.entries(cookies))
  for (var [key, value] of cookies) {
    set_simple_cookie(key, value)
  }
}

function set_simple_cookie(key, value) {
  var cookie_enabled = get_cookie('cookie_enabled')
  if (cookie_enabled != '1') {
    return
  }
  var expiry_date = new Date()
  expiry_date.setFullYear(expiry_date.getFullYear() + 6)
  value = encodeURIComponent(value)
  document.cookie = `${key}=${value}; expires=${expiry_date.toUTCString()}; path=/`
}

function get_search_params_from_cookie(name = null) {
  name = name || window.location.pathname
  name = name.replace(/^\/+|\/+$/g, '')
  var cookie_value = get_cookie(name)
  if (cookie_value == null) {
    return null
  }
  var search_params = new URLSearchParams(cookie_value)
  console.log(search_params)
  return search_params
}

function set_search_params_to_cookie(
  key,
  value,
  name = window.location.pathname
) {
  name = name.replace(/^\/+|\/+$/g, '')
  var params = get_search_params_from_cookie(name)
  params = params == null ? new URLSearchParams() : params
  if (value === '' || value === null || value === undefined) {
    params.delete(key)
  } else {
    if (params.has(key)) {
      params.delete(key)
    }
    params.append(key, value)
  }
  set_simple_cookie(name, params.toString())
  return params
}

function set_ordering_to_cookie(field_name) {
  const _name = window.location.pathname
  const param_name = 'ordering'
  let params = get_search_params_from_cookie(_name)

  if (!params) {
    params = new URLSearchParams()
  }

  const current_ordering = params.get(param_name) || ''
  const ascending_field = '+' + field_name
  const descending_field = '-' + field_name

  let new_ordering = ''

  if (current_ordering.includes(ascending_field)) {
    new_ordering = current_ordering.replace(ascending_field, '')
    new_ordering = descending_field + new_ordering
  } else if (current_ordering.includes(descending_field)) {
    new_ordering = current_ordering.replace(descending_field, '')
  } else {
    new_ordering = ascending_field + current_ordering
  }

  params.set(param_name, new_ordering)
  set_search_params_to_cookie(param_name, new_ordering)
  window.location.reload()
}

function set_sort_params_to_cookie(field_name) {
  var name = window.location.pathname
  var params = get_search_params_from_cookie(name)
  var ordering = params == null ? '' : params.get('ordering', '')

  value =
    value == '' || value == null
      ? '+'
      : value == '+'
        ? '-'
        : value == '-'
          ? ''
          : ''
  params = set_search_params_to_cookie(cookie_name, key, value)

  var trigger_element = $(`.${key}`).add(`[name='${key}']`).first()
  var element_text = trigger_element.text()
  element_text = element_text.replace(up_char, '').replace(down_char, '')
  trigger_element.text(element_text)
  set_sort_element_arrows(cookie_name)

  return params
}

function update_href(query) {
  query = new Map(Object.entries(query))
  var url = new URL(window.location.href)
  var params = new URLSearchParams(url.search)
  for (var [key, value] of query) {
    params.set(key, value)
  }

  for (var [key, value] of params) {
    if (value === undefined || value === '' || value === null) {
      params.delete(key)
    }
  }

  url.search = params.toString()
  window.location.href = url.href
}
function open_small_window(url) {
  var size_times = 1 / 4
  var width = Math.round(screen.width * size_times)
  var height = Math.round(screen.height * size_times)
  var left = Math.round((screen.width - width) / 2)
  var _top = Math.round((screen.height - height) / 2)

  var left0 = Math.round((screen.width - height) / 2)
  var _top0 = Math.round((screen.height - width) / 2)

  var _width_ = width
  var _height_ = Math.round(height * 1.2)
  var _left_ = left
  var _top_ = _top

  var windowFeatures = `width=${_width_},height=${_height_},left=${_left_},top=${_top_},resizable=yes,scrollbars=yes`
  window.open(url, '_blank', windowFeatures)
}

function set_sort_element_arrows(name) {
  var cookie_name = name
  var params = get_search_params_from_cookie(cookie_name)
  if (params == null) {
    return
  }
  for (var [key, value] of params) {
    if (key.startsWith('sort_')) {
      var trigger_element = $(`.${key}`).add(`[name='${key}']`).first()
      if (trigger_element.length > 0) {
        var element_text = trigger_element.text()
        element_text = element_text.replace(up_char, '').replace(down_char, '')
        trigger_element.text(
          element_text +
            (value == '+' ? up_char : value == '-' ? down_char : '')
        )
      }
    }
  }
}

$(document).ready(function () {
  var cookie_consent_element = $('#cookieConsent')
  var cookie_acceptance_element = $('#acceptCookies')
  var cookie_denial_element = $('#rejectCookies')
  if (document.cookie.indexOf('cookie_enabled=1') === -1) {
    cookie_consent_element.show()
  }

  cookie_acceptance_element.on('click', function () {
    var expiry_date = new Date()
    expiry_date.setFullYear(expiry_date.getFullYear() + 6)
    document.cookie = `cookie_enabled=1; expires=${expiry_date.toUTCString()}; path=/`
    cookie_consent_element.hide()
  })

  cookie_denial_element.on('click', function () {
    cookie_consent_element.hide()
  })
})

function set_page_size() {
  var page_size_element = $('#page_size')
  var page_size = page_size_element.val()

  set_search_params_to_cookie('page_size', page_size)
  location.reload()
}

$(document).ready(function () {
  page_size_forms = $('[name="page_size"]')
  if (page_size_forms.length > 0) {
    page_size_forms.on('submit', function (event) {
      event.preventDefault()
      set_page_size()
    })
  }
})

function set_page(num) {
  set_search_params_to_cookie('page_num', num)
  location.reload()
}

function delete_object(button) {
  var delete_url = button.getAttribute('data-delete-url')
  var csrf_token = button.getAttribute('data-csrf-token')
  var confirm_message = button.getAttribute('data-confirm-message')

  if (!confirm(confirm_message)) {
    return
  }

  var form = document.createElement('form')
  form.method = 'POST'
  form.action = delete_url

  var csrf_input = document.createElement('input')
  csrf_input.type = 'hidden'
  csrf_input.name = 'csrfmiddlewaretoken'
  csrf_input.value = csrf_token

  form.appendChild(csrf_input)
  document.body.appendChild(form)
  form.submit()
}

$(document).ready(function () {
  function update_sticky_left() {
    $('.table tr').each(function () {
      var leftOffset = 0
      $(this)
        .find('th.sticky-cell, td.sticky-cell')
        .each(function () {
          $(this).css('left', leftOffset + 'px')
          leftOffset += $(this).outerWidth()
        })
    })
  }

  update_sticky_left()

  $(window).resize(update_sticky_left)
})

$(document).ready(function () {
  var $q_input_element = $('.list-search-form input[name="q"]')
  var params = get_search_params_from_cookie()
  var q_value = params ? params.get('q') : null

  if (q_value) {
    $q_input_element.val(q_value)
  } else {
    $q_input_element.attr('placeholder', $q_input_element.data('placeholder'))
  }

  var q = $q_input_element.val()
  $('.search-btn').on('click', function () {
    set_search_params_to_cookie('q', q)
    window.location.reload()
  })

  $q_input_element.on('keydown', function(e) {
    if (e.key === 'Enter' || e.keyCode === 13) {
        e.preventDefault();
        set_search_params_to_cookie('q', q);
        window.location.reload();
    }
  });
})

$(document).ready(function () {
  function update_table_container_height() {
    var list_search_form = $('.list-search-form')
    var search_bottom =
      list_search_form.offset().top + list_search_form.outerHeight()
    var pagination_height = $('.pagination').outerHeight() || 0
    var footer_top = $('.copyleft-container').offset().top
    var extra_padding = 10

    var available_height =
      footer_top - search_bottom - pagination_height - extra_padding

    $('.table-container').css({
      'max-height': Math.max(available_height, 150) + 'px',
      'overflow-y': 'auto',
    })
  }

  update_table_container_height()
  $(window).resize(update_table_container_height)
})

// The end.
