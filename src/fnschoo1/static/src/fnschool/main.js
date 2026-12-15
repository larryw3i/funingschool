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
    set_cookie(key, value)
  }
}

function set_cookie(key, value) {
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
  set_cookie(name, params.toString())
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

  var windowFeatures =
    `width=${_width_}` +
    `,height=${_height_}` +
    `,left=${_left_}` +
    `,top=${_top_},` +
    `resizable=yes` +
    `,scrollbars=yes`
  window.open(url, 'small_window', windowFeatures)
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

function confirm_delete(button) {
  var $btn = $(button)
  var delete_url = $btn.data('delete-url')
  var csrf_token = $btn.data('csrf-token')
  var confirm_message = $btn.data('confirm-message')

  if (!confirm(confirm_message)) {
    return
  }

  var $form = $('<form method="POST"></form>').attr('action', delete_url)
  var $csrf_input = $('<input type="hidden" name="csrfmiddlewaretoken">').val(
    csrf_token
  )

  $form.append($csrf_input)
  $('body').append($form)
  $form.submit()
}

$(document).ready(function () {
  function stick_table_left_columns() {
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

  stick_table_left_columns()

  $(window).resize(stick_table_left_columns)
})

$(document).ready(function () {
  var $q_input_element = $('.list-search-form-input').first()
  var params = get_search_params_from_cookie()
  var q_value = params ? params.get('q') : null

  if (q_value) {
    $q_input_element.val(q_value)
  } else {
    $q_input_element.attr('placeholder', $q_input_element.data('placeholder'))
  }

  $('.list-form-search-btn').on('click', function () {
    var q = $q_input_element.val()
    set_search_params_to_cookie('q', q)
    window.location.reload()
  })
  $q_input_element.on('keydown', function (e) {
    if (e.key === 'Enter' || e.keyCode === 13) {
      e.preventDefault()
      var q = $q_input_element.val()
      set_search_params_to_cookie('q', q)
      window.location.reload()
    }
  })
})

$(document).ready(function () {
  function update_table_container_height() {
    var list_search_form = $('.list-search-form')
    var search_element_bottom =
      list_search_form.length > 0
        ? list_search_form.offset().top + list_search_form.outerHeight()
        : 0
    var pagination_height = $('.pagination').outerHeight() || 0
    var footer_top = $('.copyleft-container').offset().top
    var extra_padding = 10

    var available_height =
      footer_top - search_element_bottom - pagination_height - extra_padding

    $('.table-container').css({
      'max-height': Math.max(available_height, 150) + 'px',
      'overflow-y': 'auto',
    })
  }

  update_table_container_height()
  $(window).resize(update_table_container_height)
})

$(document).ready(function () {
  $('.i18n-json-form-control').each(function () {
    var v = $.trim($(this).val())
    if (['""', "''", '{}', '[]', 'null'].indexOf(v) !== -1) {
      $(this).val('')
    }
  })
})

$(document).ready(function () {
  var $app_navigation = $('.app-navigation')
  var $fnschool_navbar = $('.fnschool-navbar')
  var $main_container = $('main.container')
  var indicated = false

  $app_navigation.find('a').each(function (index, element) {
    if (
      $(element).attr('href') ===
      window.location.pathname + window.location.search
    ) {
      $(element).addClass('bg-danger')
      indicated = true
    } else {
      $(element).addClass('bg-primary')
    }
  })
  if (!indicated) {
    $app_navigation.prepend(
      $('<a>', {
        type: 'button',
        class: 'btn btn-danger',
        text: document.title.trim(),
      })
    )
  }

  if (!$app_navigation.length || !$fnschool_navbar.length) return

  function fix_app_navigation() {
    var fnschool_navbar_height = $fnschool_navbar.outerHeight(true) || 0
    var app_navigation_height = $app_navigation.outerHeight() || 0
    $app_navigation.css({
      position: 'fixed',
      top: fnschool_navbar_height + 'px',
      zIndex: 10,
    })
    $main_container.css(
      'padding-top',
      fnschool_navbar_height + app_navigation_height + 'px'
    )
  }

  fix_app_navigation()
  $(window).on('resize', fix_app_navigation)
})

$(document).ready(function () {
  var edit_btn_group = $('.edit-btn-group')
  var footer = $('footer.fixed-bottom')
  var form_container = $('.form-container')

  function fix_edit_btn_group() {
    if (!edit_btn_group.length || !footer.length) return
    var footer_height = footer.outerHeight(true)
    edit_btn_group.css({
      position: 'fixed',
      bottom: footer_height + 'px',
      zIndex: 10,
    })

    if (form_container.length) {
      var btn_group_height = edit_btn_group.outerHeight(true)
      form_container.css('padding-bottom', btn_group_height + 'px')
    }
  }

  fix_edit_btn_group()
  $(window).on('scroll resize', fix_edit_btn_group)
})

$(document).ready(function () {
  $('.cancel-btn').on('click', function (e) {
    e.preventDefault()
    if (window.opener) {
      window.close()
    }
  })
})

// The end.
