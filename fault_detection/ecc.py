class SECDED:
    DATA_BITS = 32
    CODE_BITS = 39
    PARITY_POSITIONS = (1, 2, 4, 8, 16, 32)

    @classmethod
    def encode(cls, data):
        if not 0 <= data < (1 << cls.DATA_BITS):
            raise ValueError("Expected unsigned 32-bit data")

        code = 0
        data_index = 0

        for pos in range(1, 39):
            if pos not in cls.PARITY_POSITIONS:
                bit = (data >> data_index) & 1
                code |= bit << (pos - 1)
                data_index += 1

        for parity_pos in cls.PARITY_POSITIONS:
            parity = 0

            for pos in range(1, 39):
                if pos & parity_pos:
                    parity ^= (code >> (pos - 1)) & 1

            code |= parity << (parity_pos - 1)

        overall_parity = code.bit_count() % 2
        code |= overall_parity << 38

        return code

    @classmethod
    def decode(cls, code):
        if not 0 <= code < (1 << cls.CODE_BITS):
            raise ValueError("Expected 39-bit codeword")

        syndrome = 0

        for parity_pos in cls.PARITY_POSITIONS:
            parity = 0

            for pos in range(1, 39):
                if pos & parity_pos:
                    parity ^= (code >> (pos - 1)) & 1

            if parity:
                syndrome |= parity_pos

        overall_error = code.bit_count() % 2

        status = "CLEAN"

        if syndrome == 0 and overall_error == 1:
            code ^= 1 << 38
            status = "CORRECTED"

        elif syndrome != 0 and overall_error == 1:
            if syndrome > 38:
                return None, "UNCORRECTABLE", code

            code ^= 1 << (syndrome - 1)
            status = "CORRECTED"

        elif syndrome != 0 and overall_error == 0:
            return None, "UNCORRECTABLE", code

        data = 0
        data_index = 0

        for pos in range(1, 39):
            if pos not in cls.PARITY_POSITIONS:
                bit = (code >> (pos - 1)) & 1
                data |= bit << data_index
                data_index += 1

        return data, status, code
