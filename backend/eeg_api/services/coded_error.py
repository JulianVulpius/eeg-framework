def as_texts(params):
    return {key: str(value) for key, value in params.items()}


class CodedError(Exception):

    def __init__(self, code, text, /, **params):
        super().__init__(text)
        self.code = code
        self.params = params


class TextParamsError(CodedError):

    def __init__(self, code, text, /, **params):
        super().__init__(code, text, **as_texts(params))
