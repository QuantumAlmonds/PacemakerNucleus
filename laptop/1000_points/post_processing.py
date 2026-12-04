import pickle as pkl


if __name__ == "__main__":
    with open("cell_dict.pkl", "rb") as f:
        cell_dict = pkl.load(f)

        for node_dic in cell_dict.values():
            for vecs in node_dic:
                (soma_v, axon_v, t_v) = node_dic[vecs]
                node_dic[vecs] = (list(soma_v), list(axon_v), list(t_v))
                print((list(soma_v), list(axon_v), list(t_v)))
    with open("cell_dict_post.pkl", "wb") as f2:
        pkl.dump(cell_dict, f2)