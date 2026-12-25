import { describe, expect, it } from 'vitest'
import { toQuill2Html } from '@/utils/ui/editorHtml'

describe('text from the editor after the update to Quill 2', () => {
  it('turns bullet and numbered lists of Quill 1 into the form of Quill 2', () => {
    expect(toQuill2Html('<p>Bitte:</p><ul><li>eins</li><li class="ql-indent-1">zwei</li></ul><ol><li>drei</li></ol>'))
      .toBe('<p>Bitte:</p><ol><li data-list="bullet">eins</li><li data-list="bullet" class="ql-indent-1">zwei</li></ol>' +
        '<ol><li data-list="ordered">drei</li></ol>')
    expect(toQuill2Html('<UL><LI>gross</LI></UL>')).toBe('<ol><li data-list="bullet">gross</LI></ol>')
  })

  it('keeps the ticks of check lists', () => {
    expect(toQuill2Html('<ul data-checked="true"><li>fertig</li></ul><ul data-checked="false"><li>offen</li></ul>'))
      .toBe('<ol><li data-list="checked">fertig</li></ol><ol><li data-list="unchecked">offen</li></ol>')
  })

  it('gives numbered items saved since the update their kind back', () => {
    const saved = '<ol><li><span class="ql-ui" contenteditable="false"></span>Schritt 1</li></ol>'
    expect(toQuill2Html(saved)).toBe('<ol><li data-list="ordered"><span class="ql-ui" contenteditable="false"></span>Schritt 1</li></ol>')
  })

  it('leaves text of Quill 2, text without lists and other values as they are', () => {
    const quill2 = '<ol><li data-list="bullet"><span class="ql-ui" contenteditable="false"></span>a</li>' +
      '<li data-list="ordered" class="ql-indent-1">b</li></ol>'
    expect(toQuill2Html(quill2)).toBe(quill2)
    const once = toQuill2Html('<ul><li>x</li></ul>')
    expect(toQuill2Html(once)).toBe(once)
    const plain = '<h2>Willkommen</h2><p><strong>Hallo</strong> <a href="https://example.org">Link</a></p>'
    expect(toQuill2Html(plain)).toBe(plain)
    expect(toQuill2Html('<p>link: <link> listing</p>')).toBe('<p>link: <link> listing</p>')
    for (const value of ['', null, undefined, 42]) expect(toQuill2Html(value)).toBe(value)
  })
})
